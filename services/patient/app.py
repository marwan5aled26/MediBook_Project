import re

import mysql.connector
import requests
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash

from config import BILLING_URL,APPOINTMENT_URL, PORT
from database import get_db_connection

app = Flask(__name__)


# one error format for the whole project
def error_response(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status


@app.errorhandler(HTTPException)
def handle_http_error(e):
    code = "NOT_FOUND" if e.code == 404 else "VALIDATION_ERROR"
    return error_response(code, e.description, e.code)


@app.errorhandler(Exception)
def handle_unexpected_error(e):
    app.logger.exception("Unexpected error")
    return error_response("INTERNAL_ERROR", "Unexpected server error", 500)


# returns the value as clean text, or "" if it is missing
def get_text(body, key):
    value = body.get(key)
    return value.strip() if isinstance(value, str) else ""


@app.get("/health")
def health():
    return jsonify({"service": "patient", "status": "UP"})


@app.post("/api/patients/register")
def register():
    # 1. read the data
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return error_response("VALIDATION_ERROR", "Body must be JSON", 400)

    name = get_text(body, "name")
    email = get_text(body, "email").lower()
    phone = get_text(body, "phone")
    password = body.get("password")
    plan_code = get_text(body, "insurance_plan_code").upper() or None

    # 2. validation
    if not name or len(name) > 100:
        return error_response("VALIDATION_ERROR", "Name is required", 400)
    if "@" not in email or len(email) > 100:
        return error_response("VALIDATION_ERROR", "Email is not valid", 400)
    if not re.fullmatch(r"01[0-9]{9}", phone):
        return error_response("VALIDATION_ERROR", "Phone must be 11 digits starting with 01", 400)
    if not isinstance(password, str) or len(password) < 6:
        return error_response("VALIDATION_ERROR", "Password must be at least 6 characters", 400)

    # 3. ask Billing if the insurance plan exists
    if plan_code:
        if not re.fullmatch(r"[A-Z0-9_]{1,20}", plan_code):
            return error_response("VALIDATION_ERROR", "Insurance plan does not exist", 400)
        try:
            reply = requests.get(f"{BILLING_URL}/api/billing/plans/{plan_code}", timeout=3)
        except requests.RequestException:
            return error_response("SERVICE_UNAVAILABLE", "Billing service is not available", 503)
        if reply.status_code == 404:
            return error_response("VALIDATION_ERROR", "Insurance plan does not exist", 400)
        if reply.status_code != 200:
            return error_response("SERVICE_UNAVAILABLE", "Billing service is not available", 503)

    # 4. hash the password and save
    password_hash = generate_password_hash(password)
    connection = get_db_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(
            "INSERT INTO patients (name, email, phone, password_hash, insurance_plan_code) "
            "VALUES (%s, %s, %s, %s, %s)",
            (name, email, phone, password_hash, plan_code),
        )
        connection.commit()
        patient_id = cursor.lastrowid
    except mysql.connector.IntegrityError:
        return error_response("EMAIL_EXISTS", "This email is already registered", 409)
    finally:
        connection.close()

    # 5. reply without the password
    return jsonify({
        "patient_id": patient_id,
        "name": name,
        "email": email,
        "phone": phone,
        "insurance_plan_code": plan_code,
        "completed_visits": 0,
    }), 201

@app.post("/api/patients/login")
def login():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return error_response("VALIDATION_ERROR", "Body must be JSON", 400)

    email = get_text(body, "email").lower()
    password = body.get("password")
    if not email or not isinstance(password, str) or not password:
        return error_response("VALIDATION_ERROR", "Email and password are required", 400)

    connection = get_db_connection()
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT patient_id, name, password_hash FROM patients WHERE email = %s",
            (email,),
        )
        patient = cursor.fetchone()
    finally:
        connection.close()

    if patient is None or not check_password_hash(patient["password_hash"], password):
        return error_response("INVALID_CREDENTIALS", "Wrong email or password", 401)

    return jsonify({"patient_id": patient["patient_id"], "name": patient["name"]})



    # gets one patient without the password hash, or None
def find_patient(patient_id):
    connection = get_db_connection()
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT patient_id, name, email, phone, insurance_plan_code, completed_visits "
            "FROM patients WHERE patient_id = %s",
            (patient_id,),
        )
        return cursor.fetchone()
    finally:
        connection.close()


@app.get("/api/patients/<int:patient_id>")
def get_profile(patient_id):
    patient = find_patient(patient_id)
    if patient is None:
        return error_response("NOT_FOUND", "Patient not found", 404)
    return jsonify(patient)


@app.put("/api/patients/<int:patient_id>/visits")
def add_visit(patient_id):
    connection = get_db_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(
            "UPDATE patients SET completed_visits = completed_visits + 1 WHERE patient_id = %s",
            (patient_id,),
        )
        connection.commit()
    finally:
        connection.close()

    patient = find_patient(patient_id)
    if patient is None:
        return error_response("NOT_FOUND", "Patient not found", 404)
    return jsonify(patient)



@app.route("/api/patients/<int:patient_id>/appointments", methods=["GET","POST"])
def get_appointments(patient_id):
    patient = find_patient(patient_id)
    if patient is None:
        return error_response("NOT_FOUND", "Patient not found", 404)

    try:
        reply = requests.get(f"{APPOINTMENT_URL}/api/appointments?patient_id={patient_id}", timeout=3)
    except requests.RequestException:
        return error_response("SERVICE_UNAVAILABLE", "Billing service is not available", 503)

    if reply.status_code != 200:
        return error_response("SERVICE_UNAVAILABLE", "Billing service is not available", 503)

    #let the returns patient and appointments in one response
    appointments = reply.json()
    return jsonify({"patient": patient, "appointments": appointments})            
if __name__ == "__main__":
    app.run(port=PORT)
