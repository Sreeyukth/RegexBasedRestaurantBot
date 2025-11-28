#flask_app.py
from flask import Flask, request, jsonify
from chatbot_core import process_user, show_menu
import os

app = Flask(__name__)

@app.route("/")
def index():
    return "Restaurant Chatbot Flask backend. Streamlit or other frontend should connect to /chat."

@app.route("/chat", methods=["POST"])
def chat():
    data = request.json
    if not data or "message" not in data:
        return jsonify({"ok": False, "error": "No message provided."}), 400
    message = data["message"]
    reply = process_user(message)
    return jsonify({"ok": True, "reply": reply})

@app.route("/menu", methods=["GET"])
def menu_route():
    return jsonify({"ok": True, "menu": show_menu()})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    # debug=True is fine for local development; remove for production
    app.run(host="127.0.0.1", port=port, debug=True)
