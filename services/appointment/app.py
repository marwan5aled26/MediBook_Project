from datetime import datetime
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



def release_slot(slot_id):
    """Undo a reservation. Never raises: it only logs if it fails."""
    try:
        reply = requests.put(f"{DOCTOR_URL}/api/slots/{slot_id}/release", timeout=3)
        if reply.status_code != 200:
            app.logger.error("Failed to release slot %s (HTTP %s)", slot_id, reply.status_code)
    except requests.RequestException:
        app.logger.error("Failed to release slot %s: Doctor service is down", slot_id)


def cancel_appointment_row(appointment_id):
    """Set the appointment to CANCELLED. Never raises: it only logs if it fails."""
    connection = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            "UPDATE appointments SET status = 'CANCELLED' WHERE appointment_id = %s",
            (appointment_id,),
        )
        connection.commit()
        cursor.close()
    except mysql.connector.Error:
        app.logger.exception("Failed to cancel appointment %s", appointment_id)
    finally:
        if connection is not None:
            connection.close()


def slot_has_appointment(slot_id):
    """True if a CONFIRMED appointment already uses this slot (or we cannot check)."""
    connection = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            "SELECT appointment_id FROM appointments WHERE slot_id = %s AND status = 'CONFIRMED'",
            (slot_id,),
        )
        rows = cursor.fetchall()
        cursor.close()
        return len(rows) > 0
    except mysql.connector.Error:
        app.logger.exception("Could not check slot %s", slot_id)
        return True
    finally:
        if connection is not None:
            connection.close()


def cancel_invoice(appointment_id):
    """Billing may have saved the invoice even if its reply never reached us."""
    try:
        reply = requests.put(f"{BILLING_URL}/api/billing/invoices/{appointment_id}/cancel", timeout=3)
        if reply.status_code not in (200, 404):   # 404 = no invoice was saved
            app.logger.error("Failed to cancel invoice of appointment %s (HTTP %s)",
                             appointment_id, reply.status_code)
    except requests.RequestException:
        app.logger.error("Failed to cancel invoice of appointment %s: Billing is down", appointment_id)





@app.route("/api/appointments/book", methods=["POST"])
def book_appointment():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return error_response("VALIDATION_ERROR", "Body must be JSON", 400)

    patient_id = body.get("patient_id")
    doctor_id = body.get("doctor_id")
    slot_id = body.get("slot_id")
    reason = body.get("reason")

    for value in (patient_id, doctor_id, slot_id):
        if type(value) is not int or value <= 0:
            return error_response("VALIDATION_ERROR", "patient_id, doctor_id and slot_id must be positive integers", 400)
    if not isinstance(reason, str):
        return error_response("VALIDATION_ERROR", "reason is required", 400)

    try:
        # Fetch patient information
        patient=requests.get(f"{PATIENT_URL}/api/patients/{patient_id}", timeout=3)
        if patient.status_code ==404:
            return error_response("NOT_FOUND", "Patient not found", 404)
        if patient.status_code != 200:
            return error_response("SERVICE_UNAVAILABLE", "Patient service is not available", 503)

        Slot=requests.get(f"{DOCTOR_URL}/api/slots/{slot_id}", timeout=3)
        if Slot.status_code ==404:
            return error_response("NOT_FOUND", "Slot not found", 404)
        if Slot.status_code != 200:
            return error_response("SERVICE_UNAVAILABLE", "Doctor service is not available", 503)

        if doctor_id != Slot.json().get("doctor_id"):
            return error_response("VALIDATION_ERROR", "Slot does not belong to the specified doctor", 400)

        # doctor info is fetched before reserving, so nothing can fail after the booking
        doctor_info = requests.get(f"{DOCTOR_URL}/api/doctors/{doctor_id}", timeout=3)
        if doctor_info.status_code == 404:
            return error_response("NOT_FOUND", "Doctor not found", 404)
        if doctor_info.status_code != 200:
            return error_response("SERVICE_UNAVAILABLE", "Doctor service is not available", 503)

    except requests.RequestException:
        app.logger.exception("A service is not available")
        return error_response("SERVICE_UNAVAILABLE", "A required service is not available", 503)

    try:
        reserve = requests.put(f"{DOCTOR_URL}/api/slots/{slot_id}/reserve", timeout=3)
    except requests.exceptions.ReadTimeout:
        # the request arrived, so the slot may be BOOKED now
        app.logger.error("Timeout while reserving slot %s", slot_id)
        if not slot_has_appointment(slot_id):
            release_slot(slot_id)
        return error_response("SERVICE_UNAVAILABLE", "Doctor service timed out", 503)
    except requests.RequestException:
        app.logger.exception("Doctor service is not available")
        return error_response("SERVICE_UNAVAILABLE", "Doctor service is not available", 503)

    if reserve.status_code != 200:
        if reserve.status_code == 409:
            return error_response("SLOT_NOT_AVAILABLE", f"Slot {slot_id} is already booked", 409)
        elif reserve.status_code == 404:
            return error_response("NOT_FOUND", "Slot not found", 404)
        else:
            return error_response("SERVICE_UNAVAILABLE", "Doctor service is not available", 503)

    appointment_id = None
    try:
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
    except mysql.connector.Error:
        app.logger.exception("Could not save the appointment")
        release_slot(slot_id)
        return error_response("SERVICE_UNAVAILABLE", "Appointment database is not available", 503)

    # billing may answer with an error or be down: both mean compensation
    try:
        billing=requests.post(f"{BILLING_URL}/api/billing/invoices", json={"appointment_id": appointment_id,
                                                                           "patient_id": patient_id,
                                                                           "doctor_id": doctor_id}, timeout=3)
        billing_ok = billing.status_code == 201
    except requests.RequestException:
        billing_ok = False

    if not billing_ok:
        release_slot(slot_id)
        cancel_appointment_row(appointment_id)
        cancel_invoice(appointment_id)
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
    doctor_data = doctor_info.json()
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
    doctor_id = request.args.get("doctor_id")
    appointment_date = request.args.get("date")

    if doctor_id is not None or appointment_date is not None:
        if not doctor_id or not appointment_date:
            return error_response(
                "VALIDATION_ERROR",
                "doctor_id and date must both be provided",
                400,
            )
        if not doctor_id.isdigit() or int(doctor_id) <= 0:
            return error_response(
                "VALIDATION_ERROR", "doctor_id must be a positive integer", 400
            )
        try:
            parsed_date = datetime.strptime(appointment_date, "%Y-%m-%d").date()
            if parsed_date.isoformat() != appointment_date:
                raise ValueError
        except ValueError:
            return error_response(
                "VALIDATION_ERROR", "date must be in YYYY-MM-DD format", 400
            )
    elif not patient_id:
        return error_response("VALIDATION_ERROR", "patient_id must be provided", 400)
    elif not patient_id.isdigit():
        return error_response("VALIDATION_ERROR", "patient_id must be a positive integer", 400)

    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        if doctor_id is not None:
            cursor.execute(
                "SELECT a.*, CAST(s.slot_date AS CHAR) AS slot_date "
                "FROM appointments AS a "
                "JOIN slots AS s ON s.slot_id = a.slot_id "
                "AND s.doctor_id = a.doctor_id "
                "WHERE a.doctor_id = %s AND s.slot_date = %s "
                "ORDER BY s.start_time, a.appointment_id",
                (int(doctor_id), parsed_date),
            )
        else:
            cursor.execute(
                "SELECT * FROM appointments "
                "WHERE patient_id = %s ORDER BY created_at DESC",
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


def call_put(url):
    """PUT to another service. Returns the HTTP status, or None if it did not answer."""
    try:
        return requests.put(url, timeout=3).status_code
    except requests.RequestException:
        app.logger.error("No answer from %s", url)
        return None


def set_status(appointment_id, old_status, new_status):
    """Change the status only if it is still old_status. True if a row changed."""
    connection = get_db_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(
            "UPDATE appointments SET status = %s WHERE appointment_id = %s AND status = %s",
            (new_status, appointment_id, old_status),
        )
        connection.commit()
        changed = cursor.rowcount == 1
        cursor.close()
        return changed
    finally:
        connection.close()


def undo_status(appointment_id, current_status):
    """Compensation: put the appointment back to CONFIRMED."""
    try:
        set_status(appointment_id, current_status, "CONFIRMED")
    except mysql.connector.Error:
        app.logger.exception("Could not restore appointment %s", appointment_id)


def notify(appointment_id, notif_type):
    """Best effort: a failed notification never fails the request."""
    try:
        reply = requests.post(
            f"{NOTIFICATION_URL}/api/notifications/send",
            json={"appointment_id": appointment_id, "type": notif_type},
            timeout=3,
        )
        if reply.status_code != 201:
            app.logger.error("Notification %s failed for appointment %s", notif_type, appointment_id)
    except requests.RequestException:
        app.logger.error("Notification service is down (appointment %s)", appointment_id)


@app.route("/api/appointments/<int:appointment_id>/cancel", methods=["PUT"])
def cancel_appointment(appointment_id):
    # 1. load the appointment
    reply, status = get_appointment(appointment_id)
    if status != 200:
        return reply, status
    slot_id = reply.get_json()["slot_id"]

    # 2. CONFIRMED -> CANCELLED (only one request can win)
    try:
        if not set_status(appointment_id, "CONFIRMED", "CANCELLED"):
            return error_response("INVALID_STATUS", f"Appointment {appointment_id} cannot be cancelled", 409)
    except mysql.connector.Error:
        app.logger.exception("Could not cancel appointment %s", appointment_id)
        return error_response("SERVICE_UNAVAILABLE", "Appointment database is not available", 503)

    # 3. release the slot (409 = it is already AVAILABLE)
    slot_url = f"{DOCTOR_URL}/api/slots/{slot_id}"
    if call_put(f"{slot_url}/release") not in (200, 409):
        call_put(f"{slot_url}/reserve")   # in case the release happened but the reply was lost
        undo_status(appointment_id, "CANCELLED")
        return error_response("SERVICE_UNAVAILABLE", "Doctor service is not available", 503)

    # 4. cancel the invoice (404 = no invoice, 409 = already cancelled)
    if call_put(f"{BILLING_URL}/api/billing/invoices/{appointment_id}/cancel") not in (200, 404, 409):
        if call_put(f"{slot_url}/reserve") == 200:
            undo_status(appointment_id, "CANCELLED")
            return error_response("SERVICE_UNAVAILABLE", "Billing service is not available", 503)
        app.logger.error("Invoice of appointment %s is still ISSUED", appointment_id)

    # 5. notify; a failure here does not undo the cancellation
    notify(appointment_id, "CANCELLED")

    # 6. return the updated appointment
    return get_appointment(appointment_id)


@app.route("/api/appointments/<int:appointment_id>/complete", methods=["PUT"])
def complete_appointment(appointment_id):
    # 1. load the appointment
    reply, status = get_appointment(appointment_id)
    if status != 200:
        return reply, status
    patient_id = reply.get_json()["patient_id"]

    # 2. CONFIRMED -> COMPLETED
    try:
        if not set_status(appointment_id, "CONFIRMED", "COMPLETED"):
            return error_response("INVALID_STATUS", f"Appointment {appointment_id} cannot be completed", 409)
    except mysql.connector.Error:
        app.logger.exception("Could not complete appointment %s", appointment_id)
        return error_response("SERVICE_UNAVAILABLE", "Appointment database is not available", 503)

    # 3. add 1 visit to the patient (this is how the loyalty discount starts)
    if call_put(f"{PATIENT_URL}/api/patients/{patient_id}/visits") != 200:
        undo_status(appointment_id, "COMPLETED")
        return error_response("SERVICE_UNAVAILABLE", "Patient service is not available", 503)

    # 4. notify; a failure here does not undo the visit
    notify(appointment_id, "COMPLETED")

    # 5. return the updated appointment
    return get_appointment(appointment_id)


@app.route("/api/appointments/<int:appointment_id>/reschedule", methods=["PUT"])
def reschedule_appointment(appointment_id):
    body = request.get_json(silent=True)

    # 1. Validate request body
    if not isinstance(body, dict):
        return error_response("VALIDATION_ERROR", "Body must be JSON", 400)

    new_slot_id = body.get("new_slot_id")

    if type(new_slot_id) is not int or new_slot_id <= 0:
        return error_response(
            "VALIDATION_ERROR",
            "new_slot_id must be a positive integer",
            400
        )

    # 2. Get the current appointment
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT appointment_id, patient_id, doctor_id, slot_id, status
            FROM appointments
            WHERE appointment_id = %s
            """,
            (appointment_id,)
        )

        appointment = cursor.fetchone()

    except mysql.connector.Error:
        app.logger.exception("Could not fetch appointment for rescheduling")
        return error_response(
            "SERVICE_UNAVAILABLE",
            "Appointment database is not available",
            503
        )

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()

    if appointment is None:
        return error_response(
            "NOT_FOUND",
            f"Appointment {appointment_id} not found",
            404
        )

    if appointment["status"] != "CONFIRMED":
        return error_response(
            "INVALID_STATUS",
            "Only confirmed appointments can be rescheduled",
            409
        )

    old_slot_id = appointment["slot_id"]
    doctor_id = appointment["doctor_id"]

    if new_slot_id == old_slot_id:
        return error_response(
            "VALIDATION_ERROR",
            "New slot must be different from the current slot",
            400
        )

    # 3. Get and validate the new slot
    try:
        slot_reply = requests.get(
            f"{DOCTOR_URL}/api/slots/{new_slot_id}",
            timeout=3
        )

        if slot_reply.status_code == 404:
            return error_response("NOT_FOUND", "New slot not found", 404)

        if slot_reply.status_code != 200:
            return error_response(
                "SERVICE_UNAVAILABLE",
                "Doctor service is not available",
                503
            )

        new_slot = slot_reply.json()

    except (requests.RequestException, ValueError):
        app.logger.exception("Could not retrieve new slot")
        return error_response(
            "SERVICE_UNAVAILABLE",
            "Doctor service is not available",
            503
        )

    if new_slot.get("doctor_id") != doctor_id:
        return error_response(
            "VALIDATION_ERROR",
            "New slot must belong to the same doctor",
            400
        )

    if new_slot.get("status") != "AVAILABLE":
        return error_response(
            "SLOT_NOT_AVAILABLE",
            f"Slot {new_slot_id} is not available",
            409
        )

    # Check for an existing confirmed appointment using this slot
    if slot_has_appointment(new_slot_id):
        return error_response(
            "SLOT_NOT_AVAILABLE",
            f"Slot {new_slot_id} is already assigned to an appointment",
            409
        )

    # 4. Reserve the new slot atomically
    try:
        reserve_reply = requests.put(
            f"{DOCTOR_URL}/api/slots/{new_slot_id}/reserve",
            timeout=3
        )

    except requests.RequestException:
        app.logger.exception("Could not reserve new slot %s", new_slot_id)
        return error_response(
            "SERVICE_UNAVAILABLE",
            "Could not confirm the new slot reservation",
            503
        )

    if reserve_reply.status_code == 409:
        return error_response(
            "SLOT_NOT_AVAILABLE",
            f"Slot {new_slot_id} is already booked",
            409
        )

    if reserve_reply.status_code == 404:
        return error_response("NOT_FOUND", "New slot not found", 404)

    if reserve_reply.status_code != 200:
        return error_response(
            "SERVICE_UNAVAILABLE",
            "Doctor service is not available",
            503
        )

    # 5. Update the appointment in the database
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            UPDATE appointments
            SET slot_id = %s
            WHERE appointment_id = %s
            AND status = 'CONFIRMED'
            AND slot_id = %s
            """,
            (new_slot_id, appointment_id, old_slot_id)
        )

        if cursor.rowcount == 0:
            connection.rollback()
            release_slot(new_slot_id)

            return error_response(
                "INVALID_STATUS",
                "Appointment changed before rescheduling could finish",
                409
            )

        connection.commit()

    except mysql.connector.Error:
        if connection is not None:
            connection.rollback()

        app.logger.exception("Failed to update appointment during rescheduling")
        release_slot(new_slot_id)

        return error_response(
            "SERVICE_UNAVAILABLE",
            "Appointment database is not available",
            503
        )

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()

    # 6. Release the old slot
    old_slot_released = True

    try:
        release_reply = requests.put(
            f"{DOCTOR_URL}/api/slots/{old_slot_id}/release",
            timeout=3
        )

        if release_reply.status_code != 200:
            old_slot_released = False
            app.logger.error(
                "Could not release old slot %s for appointment %s",
                old_slot_id,
                appointment_id
            )

    except requests.RequestException:
        old_slot_released = False
        app.logger.exception("Doctor service unavailable while releasing old slot")

    # 7. Send rescheduling notification
    notification_status = "SENT"

    try:
        notification_reply = requests.post(
            f"{NOTIFICATION_URL}/api/notifications/send",
            json={
                "appointment_id": appointment_id,
                "type": "RESCHEDULED"
            },
            timeout=3
        )

        if notification_reply.status_code != 201:
            notification_status = "FAILED"

    except requests.RequestException:
        notification_status = "FAILED"
        app.logger.exception(
            "Notification failed for appointment %s",
            appointment_id
        )

    # 8. Return the result
    return jsonify({
        "message": "Appointment rescheduled successfully",
        "appointment_id": appointment_id,
        "status": "CONFIRMED",
        "old_slot_id": old_slot_id,
        "new_slot_id": new_slot_id,
        "old_slot_released": old_slot_released,
        "notification": notification_status
    }), 200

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