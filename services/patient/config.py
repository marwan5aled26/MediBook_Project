import os
from dotenv import load_dotenv

load_dotenv()  # read the .env file

T = 7          # team number
PORT = 5004    # the port of the Patient Service

BILLING_URL = "http://127.0.0.1:5003"
APPOINTMENT_URL = "http://127.0.0.1:5001"

DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "port": int(os.getenv("DB_PORT", 3306)),
    "database": os.getenv("DB_NAME"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "ssl_disabled": True
}