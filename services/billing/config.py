import os
from dotenv import load_dotenv

load_dotenv()

T = 7
PORT = 5003

# Team parameters (derived from T)
CLINIC_NAME = f"MediBook-{T}"
BOOKING_FEE = 20 + T               # EGP, never covered by insurance
LOYALTY_THRESHOLD = 3 + (T % 3)    # completed visits
LOYALTY_DISCOUNT_RATE = 0.10

# Services this service calls
DOCTOR_URL = "http://127.0.0.1:5002"
PATIENT_URL = "http://127.0.0.1:5004"

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "127.0.0.1"),
    "port": int(os.getenv("DB_PORT", 3306)),
    "database": os.getenv("DB_NAME", "clinic_system"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "ssl_disabled": True,
}