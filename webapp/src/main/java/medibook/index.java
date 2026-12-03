from flask import Flask, jsonify, request
from database import get_db_connection

# Create the Flask application
app = Flask(__name__)


# ==========================================
# Helper Functions
# ==========================================

def error_response(code, message, status_code):
    return jsonify({
        "error": {
            "code": code,
            "message": message
        }
    }), status_code


def format_slot_time(slot):
    if slot is not None and slot["start_time"] is not None:
        total_seconds = int(slot["start_time"].total_seconds())
        
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60

        slot["start_time"] = f"{hours:02d}:{minutes:02d}"

    if slot is not None and slot["slot_date"] is not None:
        slot["slot_date"] = slot["slot_date"].isoformat()

    return slot


def format_doctor(doctor):
    if doctor is not None:
        doctor["consultation_fee"] = round(
            float(doctor["consultation_fee"]), 2
        )

    return doctor


# ==========================================
# Health Check Endpoint
# ==========================================

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({
        "service": "doctor",
        "status": "UP"
    }), 200


# ==========================================
# Get All Doctors
# ==========================================

@app.route('/api/doctors', methods=['GET'])
def get_doctors():

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        specialty = request.args.get("specialty")

        if specialty:
            cursor.execute(
                "SELECT * FROM doctors WHERE specialty = %s",
                (specialty,)
            )
        else:
            cursor.execute("SELECT * FROM doctors")

        doctors = cursor.fetchall()

        for doctor in doctors:
            format_doctor(doctor)

        return jsonify(doctors), 200

    except Exception:
        return error_response(
            "INTERNAL_ERROR",
            "Failed to retrieve doctors",
            500
        )

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


# ==========================================
# Get Doctor By ID
# ==========================================

@app.route('/api/doctors/<int:doctor_id>', methods=['GET'])
def get_doctor(doctor_id):

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM doctors WHERE doctor_id = %s",
            (doctor_id,)
        )

        doctor = cursor.fetchone()

        if doctor is None:
            return error_response(
                "NOT_FOUND",
                "Doctor not found",
                404
            )

        format_doctor(doctor)

        return jsonify(doctor), 200

    except Exception:
        return error_response(
            "INTERNAL_ERROR",
            "Failed to retrieve doctor",
            500
        )

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


# ==========================================
# Get Doctor Slots
# ==========================================

@app.route('/api/doctors/<int:doctor_id>/slots', methods=['GET'])
def get_doctor_slots(doctor_id):

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # Check if doctor exists
        cursor.execute(
            "SELECT doctor_id FROM doctors WHERE doctor_id = %s",
            (doctor_id,)
        )

        doctor = cursor.fetchone()

        if doctor is None:
            return error_response(
                "NOT_FOUND",
                "Doctor not found",
                404
            )

        # Get doctor's available slots (optionally for one date)
        date = request.args.get("date")

        sql = """
            SELECT * FROM slots
            WHERE doctor_id = %s
            AND status = 'AVAILABLE'
        """
        params = [doctor_id]

        if date:
            sql += " AND slot_date = %s"
            params.append(date)

        sql += " ORDER BY slot_date, start_time"
        cursor.execute(sql, params)
        slots = cursor.fetchall()

        for slot in slots:
            format_slot_time(slot)

        return jsonify(slots), 200

    except Exception:
        return error_response(
            "INTERNAL_ERROR",
            "Failed to retrieve doctor slots",
            500
        )

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


# ==========================================
# Get Slot By ID
# ==========================================

@app.route('/api/slots/<int:slot_id>', methods=['GET'])
def get_slot(slot_id):

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM slots WHERE slot_id = %s",
            (slot_id,)
        )

        slot = cursor.fetchone()

        if slot is None:
            return error_response(
                "NOT_FOUND",
                "Slot not found",
                404
            )

        format_slot_time(slot)

        return jsonify(slot), 200

    except Exception:
        return error_response(
            "INTERNAL_ERROR",
            "Failed to retrieve slot",
            500
        )

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


# ==========================================
# Reserve Slot
# ==========================================

@app.route('/api/slots/<int:slot_id>/reserve', methods=['PUT'])
def reserve_slot(slot_id):

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        # Reserve only if the slot is AVAILABLE
        cursor.execute(
            """
            UPDATE slots
            SET status = 'BOOKED'
            WHERE slot_id = %s
            AND status = 'AVAILABLE'
            """,
            (slot_id,)
        )

        # Check if the update failed
        if cursor.rowcount == 0:

            # Check whether the slot exists
            cursor.execute(
                "SELECT slot_id FROM slots WHERE slot_id = %s",
                (slot_id,)
            )

            slot = cursor.fetchone()

            connection.rollback()

            if slot is None:
                return error_response(
                    "NOT_FOUND",
                    "Slot not found",
                    404
                )

            return error_response(
                "SLOT_NOT_AVAILABLE",
                f"Slot {slot_id} is already booked",
                409
            )

        # Save the reservation
        connection.commit()

        return jsonify({
            "message": "Slot reserved successfully",
            "slot_id": slot_id,
            "status": "BOOKED"
        }), 200

    except Exception:
        if connection:
            connection.rollback()

        return error_response(
            "INTERNAL_ERROR",
            "Failed to reserve slot",
            500
        )

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


# ==========================================
# Release Slot
# ==========================================

@app.route('/api/slots/<int:slot_id>/release', methods=['PUT'])
def release_slot(slot_id):

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        # Release only if the slot is BOOKED
        cursor.execute(
            """
            UPDATE slots
            SET status = 'AVAILABLE'
            WHERE slot_id = %s
            AND status = 'BOOKED'
            """,
            (slot_id,)
        )

        # Check if the update failed
        if cursor.rowcount == 0:

            # Check whether the slot exists
            cursor.execute(
                "SELECT status FROM slots WHERE slot_id = %s",
                (slot_id,)
            )

            slot = cursor.fetchone()

            connection.rollback()

            if slot is None:
                return error_response(
                    "NOT_FOUND",
                    "Slot not found",
                    404
                )

            return error_response(
                "INVALID_STATUS",
                "Slot is already available",
                409
            )

        # Save the release operation
        connection.commit()

        return jsonify({
            "message": "Slot released successfully",
            "slot_id": slot_id,
            "status": "AVAILABLE"
        }), 200

    except Exception:
        if connection:
            connection.rollback()

        return error_response(
            "INTERNAL_ERROR",
            "Failed to release slot",
            500
        )

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


# ==========================================
# Handle Unknown Routes
# ==========================================

@app.errorhandler(404)
def handle_not_found(error):
    return error_response(
        "NOT_FOUND",
        "Endpoint not found",
        404
    )


# ==========================================
# Run the Service
# ==========================================

if __name__ == '__main__':
    app.run(
        host='127.0.0.1',
        port=5002,
        debug=True
    )
