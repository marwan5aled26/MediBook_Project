import os
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

PATIENT_URL="http://127.0.0.1:5004"

PORT = 5003
# Database configuration
DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "port": int(os.getenv("DB_PORT", 3306)),
    "database": os.getenv("DB_NAME"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD")
}