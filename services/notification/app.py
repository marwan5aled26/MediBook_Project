from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

from config import PORT

app = Flask(__name__)


# one error format for the whole project
def error_response(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status


@app.get("/health")
def health():
    return jsonify({"service": "notification", "status": "UP"})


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