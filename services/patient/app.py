from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

from config import PORT

app = Flask(__name__)


# one error format for the whole project
def error_response(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status


# wrong URL or wrong method
@app.errorhandler(HTTPException)
def handle_http_error(e):
    code = "NOT_FOUND" if e.code == 404 else "VALIDATION_ERROR"
    return error_response(code, e.description, e.code)


# any other unexpected error
@app.errorhandler(Exception)
def handle_unexpected_error(e):
    app.logger.exception("Unexpected error")
    return error_response("INTERNAL_ERROR", "Unexpected server error", 500)


@app.get("/health")
def health():
    return jsonify({"service": "patient", "status": "UP"})


if __name__ == "__main__":
    app.run(port=PORT)