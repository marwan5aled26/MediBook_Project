import os
from dotenv import load_dotenv

load_dotenv()

T = 7
PORT = 5005

CLINIC_NAME = f"MediBook-{T}"

# Services this service calls
APPOINTMENT_URL = "http://127.0.0.1:5001"
PATIENT_URL = "http://127.0.0.1:5004"
DOCTOR_URL = "http://127.0.0.1:5002"
BILLING_URL = "http://127.0.0.1:5003"

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "127.0.0.1"),
    "port": int(os.getenv("DB_PORT", 3306)),
    "database": os.getenv("DB_NAME", "clinic_system"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "ssl_disabled": True,
}