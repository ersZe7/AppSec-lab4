from flask import Flask, request, jsonify
import configparser
import os
import pickle
from dotenv import load_dotenv

load_dotenv()  

CONFIG = configparser.ConfigParser()
CONFIG.read("config.ini")

HARDCODED_API_KEY = "AKIAEXAMPLEHARDCODED"

app = Flask(__name__)

DEBUG = os.getenv("DEBUG", "true").lower() in ("1", "true", "yes")
app.config["DEBUG"] = DEBUG

@app.route("/")
def index():
    return "Hello — vulnerable lab app. Endpoints: /error /secrets /config /deserialize /login"


@app.route("/error")
def error():
    return 1 / 0  


@app.route("/secrets")
def secrets():
    secret_from_env = os.getenv("SECRET_KEY", "NO_ENV_SECRET")
    db_pass = CONFIG.get("database", "password", fallback="NO_DB_PASS")
    return jsonify({
        "hardcoded_api_key": HARDCODED_API_KEY,
        "secret_from_env": secret_from_env,
        "db_password_from_config": db_pass
    })


@app.route("/config")
def config_dump():
    content = {}
    for section in CONFIG.sections():
        content[section] = dict(CONFIG[section])
    return jsonify({
        "config": content
    })


@app.route("/deserialize", methods=["POST"])
def deserialize():
    raw = request.data
    try:
        obj = pickle.loads(raw)  
        return jsonify({"received": repr(obj)})
    except Exception as e:
        return jsonify({"error": str(e)}), 400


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
    print("Starting vulnerable Flask app (DEBUG={})".format(DEBUG))
    app.run(host="127.0.0.1", port=5000, debug=DEBUG)
