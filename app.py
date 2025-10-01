from flask import Flask, request, jsonify
import configparser
import os
import pickle
from dotenv import load_dotenv

# ------ Load .env and config.ini (demonstration of bad practices) ------
load_dotenv()  # loads .env into environment variables

CONFIG = configparser.ConfigParser()
CONFIG.read("config.ini")

# Hardcoded secret (intentional vulnerability for lab)
HARDCODED_API_KEY = "AKIAEXAMPLEHARDCODED"

app = Flask(__name__)

# Expose debug mode from .env so stack traces appear when DEBUG=true
DEBUG = os.getenv("DEBUG", "true").lower() in ("1", "true", "yes")
app.config["DEBUG"] = DEBUG

@app.route("/")
def index():
    return "Hello — vulnerable lab app. Endpoints: /error /secrets /config /deserialize /login"

# 1) Error endpoint — causes an unhandled exception to demonstrate stack trace disclosure
@app.route("/error")
def error():
    # Intentional crash to show stack trace / internal info when DEBUG=True
    return 1 / 0  # ZeroDivisionError

# 2) Endpoint that returns a "secret" (demonstrates hardcoded secrets + leaking)
@app.route("/secrets")
def secrets():
    # Reads from a mix of sources to show risk surface
    secret_from_env = os.getenv("SECRET_KEY", "NO_ENV_SECRET")
    db_pass = CONFIG.get("database", "password", fallback="NO_DB_PASS")
    return jsonify({
        "hardcoded_api_key": HARDCODED_API_KEY,
        "secret_from_env": secret_from_env,
        "db_password_from_config": db_pass
    })

# 3) Endpoint that returns the raw config file contents (internal info disclosure)
@app.route("/config")
def config_dump():
    content = {}
    for section in CONFIG.sections():
        content[section] = dict(CONFIG[section])
    return jsonify({
        "config": content
    })

# 4) Unsafe deserialization endpoint (demonstrates remote code execution vector with pickle)
@app.route("/deserialize", methods=["POST"])
def deserialize():
    # WARNING: insecure deserialization with pickle
    raw = request.data
    try:
        obj = pickle.loads(raw)  # <-- intentionally insecure
        return jsonify({"received": repr(obj)})
    except Exception as e:
        # Return error message (still leaks info since DEBUG may be true)
        return jsonify({"error": str(e)}), 400

# 5) Simple login using hardcoded credentials (demonstrates credentials in code)
@app.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    username = data.get("username")
    password = data.get("password")
    # Hardcoded creds
    if username == "admin" and password == "admin123":
        return jsonify({"status": "ok", "token": "fake-jwt-token"})
    return jsonify({"status": "fail"}), 401

if __name__ == "__main__":
    # Run only for local demonstration
    print("Starting vulnerable Flask app (DEBUG={})".format(DEBUG))
    app.run(host="127.0.0.1", port=5000, debug=DEBUG)
