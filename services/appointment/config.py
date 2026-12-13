import os
from dotenv import load_dotenv

load_dotenv()

T = 7 
PORT = 5001

# Services this service calls
DOCTOR_URL = "http://127.0.0.1:5002"
PATIENT_URL = "http://127.0.0.1:5004"
BILLING_URL = "http://127.0.0.1:5003"
NOTIFICATION_URL = "http://127.0.0.1:5005"

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "127.0.0.1"),
    "port": int(os.getenv("DB_PORT", 3306)),
    "database": os.getenv("DB_NAME", "clinic_system"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "ssl_disabled": True,
}