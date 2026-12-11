from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException
import mysql.connector
from database import get_db_connection


from config import PORT

app = Flask(__name__)

# one error format for the whole project
def error_response(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status


@app.get("/health")
def health():
    return jsonify({"service": "appointment", "status": "UP"})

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