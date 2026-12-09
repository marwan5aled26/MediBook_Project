from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

import mysql.connector
import requests
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException
from database import get_db_connection
import config
from config import PORT, PATIENT_URL, DOCTOR_URL

# Create the Flask application
app = Flask(__name__)

CENT = Decimal("0.01")
BOOKING_FEE = Decimal(str(config.BOOKING_FEE)).quantize(CENT)
LOYALTY_DISCOUNT_RATE = Decimal(str(config.LOYALTY_DISCOUNT_RATE))
LOYALTY_VISIT_THRESHOLD = config.LOYALTY_THRESHOLD


def error_response(code, message, status_code):
    return jsonify({
        "error": {
            "code": code,
            "message": message,
        }
    }), status_code


def money(value):
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


@app.errorhandler(HTTPException)
def handle_http_error(e):
    code = "NOT_FOUND" if e.code == 404 else "VALIDATION_ERROR"
    return error_response(code, e.description, e.code)


@app.errorhandler(Exception)
def handle_unexpected_error(e):
    app.logger.exception("Unexpected error")
    return error_response("INTERNAL_ERROR", "Unexpected server error", 500)


@app.route('/health', methods=['GET'])
def health():
    return jsonify({"service": "billing", "status": "UP"}), 200


@app.route('/api/billing/plans/<string:plan_code>',methods=['GET'])
def get_billing_plan(plan_code):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Query to fetch the billing plan by plan_code
        query = "SELECT * FROM insurance_plans WHERE plan_code = %s"
        cursor.execute(query, (plan_code,))
        plan = cursor.fetchone()

        # Close the database connection
        cursor.close()
        conn.close()

        if plan:
            # Decimal -> number (jsonify would return strings like "50.00")
            plan["coverage_percent"] = float(plan["coverage_percent"])
            plan["max_coverage"] = float(plan["max_coverage"])
            return jsonify(plan), 200
        else:
            return error_response("NOT_FOUND", "Insurance plan not found", 404)

    except mysql.connector.Error:
        app.logger.exception("Billing database is not available")
        return error_response("SERVICE_UNAVAILABLE", "Billing database is not available", 503)

@app.route('/api/billing/quote', methods=['POST'])
def get_billing_quote():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return error_response("VALIDATION_ERROR", "Body must be JSON", 400)

    patient_id = body.get("patient_id")
    doctor_id = body.get("doctor_id")
    if type(patient_id) is not int or patient_id <= 0:
        return error_response("VALIDATION_ERROR", "patient_id must be a positive integer", 400)
    if type(doctor_id) is not int or doctor_id <= 0:
        return error_response("VALIDATION_ERROR", "doctor_id must be a positive integer", 400)

    try:
        patient_reply = requests.get(
            f"{PATIENT_URL}/api/patients/{patient_id}",
            timeout=3,
        )
    except requests.RequestException:
        app.logger.exception("Patient service unavailable while creating billing quote")
        return error_response("SERVICE_UNAVAILABLE", "Patient service is not available", 503)

    if patient_reply.status_code == 404:
        return error_response("NOT_FOUND", "Patient not found", 404)
    if patient_reply.status_code != 200:
        app.logger.error("Patient service returned HTTP %s", patient_reply.status_code)
        return error_response("SERVICE_UNAVAILABLE", "Patient service is not available", 503)

    try:
        patient = patient_reply.json()
    except ValueError:
        app.logger.exception("Patient service returned invalid JSON")
        return error_response("SERVICE_UNAVAILABLE", "Patient service returned an invalid response", 503)

    if (
        not isinstance(patient, dict)
        or type(patient.get("completed_visits")) is not int
        or patient["completed_visits"] < 0
    ):
        app.logger.error("Patient service returned an invalid patient record")
        return error_response("SERVICE_UNAVAILABLE", "Patient service returned an invalid response", 503)

    plan_code = patient.get("insurance_plan_code")
    if plan_code is not None and not isinstance(plan_code, str):
        app.logger.error("Patient service returned an invalid insurance plan code")
        return error_response("SERVICE_UNAVAILABLE", "Patient service returned an invalid response", 503)

    try:
        doctor_reply = requests.get(
            f"{DOCTOR_URL}/api/doctors/{doctor_id}",
            timeout=3,
        )
    except requests.RequestException:
        app.logger.exception("Doctor service unavailable while creating billing quote")
        return error_response("SERVICE_UNAVAILABLE", "Doctor service is not available", 503)

    if doctor_reply.status_code == 404:
        return error_response("NOT_FOUND", "Doctor not found", 404)
    if doctor_reply.status_code != 200:
        app.logger.error("Doctor service returned HTTP %s", doctor_reply.status_code)
        return error_response("SERVICE_UNAVAILABLE", "Doctor service is not available", 503)

    try:
        doctor = doctor_reply.json()
        consultation_fee = money(doctor["consultation_fee"])
    except (ValueError, KeyError, TypeError, InvalidOperation):
        app.logger.exception("Doctor service returned an invalid response")
        return error_response("SERVICE_UNAVAILABLE", "Doctor service returned an invalid response", 503)

    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        plan = None
        if plan_code:
            cursor.execute(
                "SELECT coverage_percent, max_coverage FROM insurance_plans WHERE plan_code = %s",
                (plan_code,),
            )
            plan = cursor.fetchone()
            if plan is None:
                return error_response("NOT_FOUND", "Insurance plan not found", 404)

        loyalty_discount = (
            money(consultation_fee * LOYALTY_DISCOUNT_RATE)
            if patient["completed_visits"] >= LOYALTY_VISIT_THRESHOLD
            else Decimal("0.00")
        )
        eligible_fee = consultation_fee - loyalty_discount

        insurance_covered = Decimal("0.00")
        if plan is not None:
            coverage_rate = Decimal(str(plan["coverage_percent"])) / Decimal("100")
            max_coverage = money(plan["max_coverage"])
            insurance_covered = money(min(
                eligible_fee * coverage_rate,
                max_coverage,
            ))

        total = eligible_fee - insurance_covered + BOOKING_FEE
        return jsonify({
            "patient_id": patient_id,
            "consultation_fee": float(consultation_fee),
            "loyalty_discount": float(loyalty_discount),
            "insurance_plan": plan_code,
            "insurance_covered": float(insurance_covered),
            "booking_fee": float(BOOKING_FEE),
            "total": float(total),
        }), 200
    except mysql.connector.Error:
        app.logger.exception("Database unavailable while creating billing quote")
        return error_response("SERVICE_UNAVAILABLE", "Billing database is not available", 503)
    except (InvalidOperation, KeyError, TypeError, ValueError):
        app.logger.exception("Invalid billing data while creating quote")
        return error_response("INTERNAL_ERROR", "Could not calculate billing quote", 500)
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()


@app.route('/api/billing/invoices', methods=['POST'])
def create_invoice():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return error_response("VALIDATION_ERROR", "Body must be JSON", 400)

    patient_id = body.get("patient_id")
    doctor_id = body.get("doctor_id")
    appointment_id = body.get("appointment_id")

    if type(patient_id) is not int or patient_id <= 0:
        return error_response("VALIDATION_ERROR", "patient_id must be a positive integer", 400)
    if type(doctor_id) is not int or doctor_id <= 0:
        return error_response("VALIDATION_ERROR", "doctor_id must be a positive integer", 400)
    if type(appointment_id) is not int or appointment_id <= 0:
        return error_response("VALIDATION_ERROR", "appointment_id must be a positive integer", 400)

    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT invoice_id FROM invoices WHERE appointment_id = %s",
            (appointment_id,),
        )
        existing_invoice = cursor.fetchone()
        if existing_invoice is not None:
            return error_response("INVOICE_EXISTS", "This appointment already has an invoice", 409)
    except mysql.connector.Error:
        app.logger.exception("Database unavailable while checking for existing invoice")
        return error_response("SERVICE_UNAVAILABLE", "Billing database is not available", 503)
    finally:
        try:
            if cursor is not None:
                cursor.close()
        finally:
            if connection is not None:
                connection.close()

    try:
        quote_response = requests.post(
            f"http://127.0.0.1:{PORT}/api/billing/quote",
            json={"patient_id": patient_id, "doctor_id": doctor_id},
            timeout=3,
        )
    except requests.RequestException:
        app.logger.exception("Billing quote unavailable while creating invoice")
        return error_response("SERVICE_UNAVAILABLE", "Billing quote is not available", 503)

    try:
        quote = quote_response.json()
    except ValueError:
        app.logger.error("Billing quote returned invalid JSON with HTTP %s", quote_response.status_code)
        return error_response("SERVICE_UNAVAILABLE", "Billing quote returned an invalid response", 503)

    if quote_response.status_code != 200:
        if quote_response.status_code in (400, 404, 503) and isinstance(quote, dict):
            return jsonify(quote), quote_response.status_code
        app.logger.error("Billing quote returned HTTP %s", quote_response.status_code)
        return error_response("SERVICE_UNAVAILABLE", "Billing quote is not available", 503)

    quote_fields = (
        "consultation_fee",
        "loyalty_discount",
        "insurance_covered",
        "booking_fee",
        "total",
    )
    if not isinstance(quote, dict) or any(field not in quote for field in quote_fields):
        app.logger.error("Billing quote returned an incomplete response")
        return error_response("SERVICE_UNAVAILABLE", "Billing quote returned an invalid response", 503)

    invoice = {
        "appointment_id": appointment_id,
        "patient_id": patient_id,
        "consultation_fee": quote["consultation_fee"],
        "loyalty_discount": quote["loyalty_discount"],
        "insurance_covered": quote["insurance_covered"],
        "booking_fee": quote["booking_fee"],
        "total": quote["total"],
        "status": "ISSUED",
    }

    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            "INSERT INTO invoices (appointment_id, patient_id, consultation_fee, loyalty_discount, insurance_covered, booking_fee, total, status) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            (
                invoice["appointment_id"],
                invoice["patient_id"],
                invoice["consultation_fee"],
                invoice["loyalty_discount"],
                invoice["insurance_covered"],
                invoice["booking_fee"],
                invoice["total"],
                invoice["status"],
            ),
        )
        connection.commit()
        invoice["invoice_id"] = cursor.lastrowid
    except mysql.connector.IntegrityError as error:
        if connection is not None:
            connection.rollback()
        if error.errno == 1062:
            return error_response("INVOICE_EXISTS", "This appointment already has an invoice", 409)
        app.logger.exception("Could not save invoice")
        return error_response("SERVICE_UNAVAILABLE", "Billing database is not available", 503)
    except mysql.connector.Error:
        if connection is not None:
            connection.rollback()
        app.logger.exception("Database unavailable while creating invoice")
        return error_response("SERVICE_UNAVAILABLE", "Billing database is not available", 503)
    finally:
        try:
            if cursor is not None:
                cursor.close()
        finally:
            if connection is not None:
                connection.close()

    return jsonify(invoice), 201



@app.route('/api/billing/invoices/<int:appointment_id>', methods=['GET'])
def get_invoice(appointment_id):
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT * FROM invoices WHERE appointment_id = %s",
            (appointment_id,),
        )
        invoice = cursor.fetchone()
        if not invoice:
            return error_response("NOT_FOUND", "Invoice not found", 404)
        for field in ("consultation_fee", "loyalty_discount", "insurance_covered", "booking_fee", "total"):
            invoice[field] = float(invoice[field])
        if invoice.get("created_at") is not None:
            invoice["created_at"] = str(invoice["created_at"])
        return jsonify(invoice), 200
    except mysql.connector.Error:
        app.logger.exception("Database unavailable while fetching invoice")
        return error_response("SERVICE_UNAVAILABLE", "Billing database is not available", 503)
    finally:
        try:
            if cursor is not None:
                cursor.close()
        finally:
            if connection is not None:
                connection.close()

@app.route('/api/billing/invoices/<int:appointment_id>/cancel', methods=['PUT'])
def cancel_invoice(appointment_id):
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT status FROM invoices WHERE appointment_id = %s",
            (appointment_id,),
        )
        invoice = cursor.fetchone()
        if invoice is None:
            return error_response("NOT_FOUND", "Invoice not found", 404)
        if invoice["status"] != "ISSUED":
            return error_response("INVALID_STATUS", "Invoice is already cancelled", 409)

        cursor.execute(
            "UPDATE invoices SET status = 'CANCELLED' WHERE appointment_id = %s",
            (appointment_id,),
        )
        connection.commit()
        return jsonify({"message": "Invoice cancelled successfully"}), 200
    except mysql.connector.Error:
        if connection is not None:
            connection.rollback()
        app.logger.exception("Database unavailable while cancelling invoice")
        return error_response("SERVICE_UNAVAILABLE", "Billing database is not available", 503)
    finally:
        try:
            if cursor is not None:
                cursor.close()
        finally:
            if connection is not None:
                connection.close()

if __name__ == '__main__':
    app.run(port=PORT, debug=True)