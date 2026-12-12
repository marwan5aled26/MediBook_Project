import mysql.connector
import requests
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

from config import (PORT, CLINIC_NAME, APPOINTMENT_URL, PATIENT_URL,
                    DOCTOR_URL, BILLING_URL)
from database import get_db_connection

app = Flask(__name__)

NOTIFICATION_TYPES = ("CONFIRMED", "CANCELLED", "COMPLETED", "RESCHEDULED")


# one error format for the whole project
def error_response(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status


class ServiceError(Exception):
    """Raised when another service fails or the ID is not found."""
    def __init__(self, code, message, status):
        self.code, self.message, self.status = code, message, status


def fetch(service_name, url):
    """GET a JSON object from another service (timeout=3)."""
    try:
        reply = requests.get(url, timeout=3)
    except requests.RequestException:
        app.logger.exception("%s service unavailable", service_name)
        raise ServiceError("SERVICE_UNAVAILABLE",
                           f"{service_name} service is not available", 503)

    if reply.status_code == 404:
        raise ServiceError("NOT_FOUND", f"{service_name} record not found", 404)
    if reply.status_code != 200:
        raise ServiceError("SERVICE_UNAVAILABLE",
                           f"{service_name} service is not available", 503)
    try:
        return reply.json()
    except ValueError:
        raise ServiceError("SERVICE_UNAVAILABLE",
                           f"{service_name} service returned an invalid response", 503)


def collect_data(appointment_id, notif_type):
    """Call the other services and return everything the message needs."""
    appointment = fetch("Appointment",
                        f"{APPOINTMENT_URL}/api/appointments/{appointment_id}")
    patient = fetch("Patient",
                    f"{PATIENT_URL}/api/patients/{appointment['patient_id']}")
    doctor = fetch("Doctor",
                   f"{DOCTOR_URL}/api/doctors/{appointment['doctor_id']}")
    slot = fetch("Doctor",
                 f"{DOCTOR_URL}/api/slots/{appointment['slot_id']}")

    invoice = None
    if notif_type == "CONFIRMED":      # only CONFIRMED needs the price
        invoice = fetch("Billing",
                        f"{BILLING_URL}/api/billing/invoices/{appointment_id}")

    return {
        "appointment_id": appointment_id,
        "patient_id": patient["patient_id"],
        "patient_name": patient["name"],
        "email": patient["email"],
        "phone": patient["phone"],
        "doctor_name": doctor["name"],
        "room": doctor["room"],
        "slot_date": slot["slot_date"],
        "start_time": slot["start_time"],
        "total": invoice["total"] if invoice else None,
    }


def build_messages(notif_type, d):
    """Return (subject, email_body, sms_text) for one notification."""
    n = d["appointment_id"]
    first_name = d["patient_name"].split()[0] if d["patient_name"] else "Patient"
    doctor, room = d["doctor_name"], d["room"]
    date, time = d["slot_date"], d["start_time"]

    if notif_type == "CONFIRMED":
        amount = f"{d['total']:.2f}"
        subject = f"Appointment #{n} confirmed"
        body = (f"Dear {first_name}, your appointment with {doctor} is on "
                f"{date} at {time}, room {room}. Amount due: {amount} EGP.")
        sms = f"Appt #{n} confirmed {date} {time}. Pay {amount} EGP."
    elif notif_type == "CANCELLED":
        subject = f"Appointment #{n} cancelled"
        body = (f"Dear {first_name}, your appointment with {doctor} on "
                f"{date} at {time} has been cancelled.")
        sms = f"Appt #{n} cancelled ({date} {time})."
    elif notif_type == "COMPLETED":
        subject = f"Appointment #{n} completed"
        body = (f"Dear {first_name}, thank you for visiting {doctor} on "
                f"{date}. We wish you good health.")
        sms = f"Appt #{n} completed. Thank you for visiting."
    else:  # RESCHEDULED
        subject = f"Appointment #{n} rescheduled"
        body = (f"Dear {first_name}, your appointment with {doctor} has been "
                f"moved to {date} at {time}, room {room}.")
        sms = f"Appt #{n} rescheduled to {date} {time}."

    return subject, body, sms


def send_to_console(data, subject, body, sms):
    print(f"\nEMAIL TO: {data['email']}", flush=True)
    print(f"Subject: [{CLINIC_NAME}] {subject}", flush=True)
    print(f"Body: {body}", flush=True)
    print(f"SMS TO: {data['phone']} | {CLINIC_NAME}: {sms}\n", flush=True)


def log_messages(data, notif_type, email_text, sms_text):
    """Insert 2 rows (EMAIL + SMS) into notification_log."""
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        sql = (
            "INSERT INTO notification_log "
            "(appointment_id, patient_id, channel, type, message) "
            "VALUES (%s, %s, %s, %s, %s)"
        )
        rows = [
            (data["appointment_id"], data["patient_id"], "EMAIL", notif_type, email_text),
            (data["appointment_id"], data["patient_id"], "SMS", notif_type, sms_text),
        ]
        cursor.executemany(sql, rows)
        connection.commit()            # without this, nothing is saved
    except mysql.connector.Error:
        if connection is not None:
            connection.rollback()
        app.logger.exception("Database unavailable while logging notification")
        raise ServiceError("SERVICE_UNAVAILABLE",
                           "Notification database is not available", 503)
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()


@app.errorhandler(ServiceError)
def handle_service_error(e):
    return error_response(e.code, e.message, e.status)


@app.get("/health")
def health():
    return jsonify({"service": "notification", "status": "UP"})


@app.post("/api/notifications/send")
def send_notification():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return error_response("VALIDATION_ERROR", "Body must be JSON", 400)

    appointment_id = body.get("appointment_id")
    notif_type = body.get("type")

    if type(appointment_id) is not int or appointment_id <= 0:
        return error_response("VALIDATION_ERROR",
                              "appointment_id must be a positive integer", 400)
    if notif_type not in NOTIFICATION_TYPES:
        return error_response("VALIDATION_ERROR",
                              f"type must be one of {', '.join(NOTIFICATION_TYPES)}", 400)

    try:
        data = collect_data(appointment_id, notif_type)
        subject, body, sms = build_messages(notif_type, data)
    except (KeyError, TypeError):
        app.logger.exception("A service returned an unexpected response")
        return error_response("SERVICE_UNAVAILABLE",
                              "A service returned an invalid response", 503)

    email_text = f"[{CLINIC_NAME}] {subject}\n{body}"
    sms_text = f"{CLINIC_NAME}: {sms}"

    log_messages(data, notif_type, email_text, sms_text)
    send_to_console(data, subject, body, sms)

    return jsonify({"logged": 2}), 201


@app.get("/api/notifications")
def list_notifications():
    raw_id = request.args.get("patient_id")
    if raw_id is None:
        return error_response("VALIDATION_ERROR", "patient_id is required", 400)
    try:
        patient_id = int(raw_id)
    except ValueError:
        return error_response("VALIDATION_ERROR",
                              "patient_id must be a positive integer", 400)
    if patient_id <= 0:
        return error_response("VALIDATION_ERROR",
                              "patient_id must be a positive integer", 400)

    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT notification_id, appointment_id, patient_id, channel, "
            "type, message, sent_at "
            "FROM notification_log WHERE patient_id = %s "
            "ORDER BY notification_id DESC",
            (patient_id,),
        )
        rows = cursor.fetchall()
    except mysql.connector.Error:
        app.logger.exception("Database unavailable while listing notifications")
        return error_response("SERVICE_UNAVAILABLE",
                              "Notification database is not available", 503)
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()

    for row in rows:                      # TIMESTAMP -> string for jsonify
        row["sent_at"] = str(row["sent_at"])

    return jsonify(rows), 200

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