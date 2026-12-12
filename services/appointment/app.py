from flask import Flask, jsonify,request
from werkzeug.exceptions import HTTPException
import requests
import mysql.connector
from database import get_db_connection
from config import PATIENT_URL,DOCTOR_URL,BILLING_URL,NOTIFICATION_URL,PORT




app = Flask(__name__)

# one error format for the whole project
def error_response(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status


@app.get("/health")
def health():
    return jsonify({"service": "appointment", "status": "UP"})






@app.route("/api/appointments/book", methods=["POST"])
def book_appointment():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return error_response("VALIDATION_ERROR", "Body must be JSON", 400)

    patient_id = body.get("patient_id")
    doctor_id = body.get("doctor_id")
    slot_id = body.get("slot_id")
    reason = body.get("reason")

    # Fetch patient information
    patient=requests.get(f"{PATIENT_URL}/api/patients/{patient_id}")
    if patient.status_code ==404:
        return error_response("NOT_FOUND", "Patient not found", 404)

    Slot=requests.get(f"{DOCTOR_URL}/api/slots/{slot_id}")
    if Slot.status_code ==404:
        return error_response("NOT_FOUND", "Slot not found", 404)

    if doctor_id != Slot.json().get("doctor_id"):
        return error_response("VALIDATION_ERROR", "Slot does not belong to the specified doctor", 400)

    reserve=requests.put(f"{DOCTOR_URL}/api/slots/{slot_id}/reserve")

    if reserve.status_code != 200:
        if reserve.status_code == 409:
            return error_response("CONFLICT", "SLOT_NOT_AVAILABLE", 409)
        elif reserve.status_code == 404:
            return error_response("NOT_FOUND", "Slot not found", 404)
        else:
            return error_response("SERVICE_UNAVAILABLE", "Doctor service is not available", 503)

    appointment_id = None
    connection = get_db_connection()
    cursor = connection.cursor()
    cursor.execute(
        "INSERT INTO appointments (patient_id, doctor_id, slot_id, reason, status) "
        "VALUES (%s, %s, %s, %s, 'CONFIRMED')",
        (patient_id, doctor_id, slot_id, reason),
    )
    appointment_id = cursor.lastrowid
    connection.commit()
    cursor.close()
    connection.close()
    billing=requests.post(f"{BILLING_URL}/api/billing/invoices", json={"appointment_id": appointment_id,
                                                                       "patient_id": patient_id,
                                                                       "doctor_id": doctor_id})

    if billing.status_code != 201:
        releaese=requests.put(f"{DOCTOR_URL}/api/slots/{slot_id}/release")
        if releaese.status_code != 200:
            app.logger.error(f"Failed to release slot {slot_id} after billing failure")
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute("""
                    UPDATE appointments SET status = 'CANCELLED' WHERE appointment_id = %s
                """, (appointment_id,))
        connection.commit()
        cursor.close()
        connection.close()
        return error_response("SERVICE_UNAVAILABLE", "Billing service is not available", 503)

    notification_status = "SENT"
    try:
        notification = requests.post(
            f"{NOTIFICATION_URL}/api/notifications/send",
            json={"appointment_id": appointment_id, "type": "CONFIRMED"},
            timeout=3,
        )
        if notification.status_code != 201:
            notification_status = "FAILED"
            app.logger.error(
                "Notification service returned status %s for appointment %s",
                notification.status_code,
                appointment_id,
            )
    except requests.RequestException:
        notification_status = "FAILED"
        app.logger.exception(
            "Notification service unavailable for appointment %s", appointment_id
        )
    doctor_info = requests.get(f"{DOCTOR_URL}/api/doctors/{doctor_id}")
    if doctor_info.status_code == 200:
        doctor_data = doctor_info.json()
    else:
        app.logger.error(
            "Failed to fetch doctor info for doctor_id %s, status code: %s",
            doctor_id,
            doctor_info.status_code,
        )
        return error_response(
            "SERVICE_UNAVAILABLE", "Doctor service is not available", 503
        )

    slot_data = Slot.json()
    invoice_data = billing.json()
    response_data = {
        "appointment_id": appointment_id,
        "status": "CONFIRMED",
        "doctor": {
            "doctor_id": doctor_data["doctor_id"],
            "name": doctor_data["name"],
            "room": doctor_data["room"],
        },
        "slot": {
            "slot_id": slot_data["slot_id"],
            "slot_date": slot_data["slot_date"],
            "start_time": slot_data["start_time"],
        },
        "invoice": {
            "total": invoice_data["total"],
            "insurance_covered": invoice_data["insurance_covered"],
            "booking_fee": invoice_data["booking_fee"],
        },
        "notification": notification_status,
    }
    return jsonify(response_data), 201


@app.get("/api/appointments/<int:appointment_id>")
def get_appointment(appointment_id):
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT appointment_id, patient_id, doctor_id, slot_id, reason, "
            "status, created_at, updated_at "
            "FROM appointments WHERE appointment_id = %s",
            (appointment_id,),
        )
        appointment = cursor.fetchone()
    except mysql.connector.Error:
        app.logger.exception("Database unavailable while fetching appointment")
        return error_response("SERVICE_UNAVAILABLE",
                              "Appointment database is not available", 503)
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()

    if appointment is None:
        return error_response("NOT_FOUND",
                              f"Appointment {appointment_id} not found", 404)

    # TIMESTAMP columns come back as datetime: jsonify needs strings
    for field in ("created_at", "updated_at"):
        if appointment[field] is not None:
            appointment[field] = str(appointment[field])

    return jsonify(appointment), 200




@app.route("/api/appointments", methods=["GET"])
def get_appointments():
    patient_id = request.args.get("patient_id")

    if not patient_id:
        return error_response("VALIDATION_ERROR", "patient_id must be provided", 400)

    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        if patient_id:
            cursor.execute(
                "SELECT * "
                "FROM appointments WHERE patient_id = %s Order BY created_at DESC",
                (patient_id,),
            )

        appointments = cursor.fetchall()
    except mysql.connector.Error:
        app.logger.exception("Database unavailable while fetching appointments")
        return error_response("SERVICE_UNAVAILABLE",
                              "Appointment database is not available", 503)
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()

    # TIMESTAMP columns come back as datetime: jsonify needs strings
    for appointment in appointments:
        for field in ("created_at", "updated_at"):
            if appointment[field] is not None:
                appointment[field] = str(appointment[field])

    return jsonify(appointments), 200





@app.errorhandler(HTTPException)
def handle_http_error(e):
    codes = {400: "VALIDATION_ERROR", 404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED"}
    return error_response(codes.get(e.code, "HTTP_ERROR"), e.description, e.code)


@app.errorhandler(Exception)
def handle_unexpected_error(e):
    app.logger.exception("Unexpected error")
    return error_response("INTERNAL_ERROR", "Unexpected server error", 500)

if __name__ == "__main__":
    app.run(port=PORT)