import requests
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

from config import PORT, APPOINTMENT_URL, PATIENT_URL, DOCTOR_URL, BILLING_URL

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
    except (KeyError, TypeError):
        app.logger.exception("A service returned an unexpected response")
        return error_response("SERVICE_UNAVAILABLE",
                              "A service returned an invalid response", 503)

    # temporary: show what we collected 
    return jsonify(data), 200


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