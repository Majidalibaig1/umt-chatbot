"""Flask web server for the University Information Chatbot."""
import os
from pathlib import Path

from flask import Flask, jsonify, render_template, request

from chatbot import ChatBot

MAX_MESSAGE_LENGTH = 500
DEFAULT_KNOWLEDGE = Path(__file__).parent / "data" / "knowledge.json"

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
bot = ChatBot(os.environ.get("KNOWLEDGE_FILE", DEFAULT_KNOWLEDGE))


@app.get("/")
def home():
    return render_template("index.html", university=bot.info)


@app.post("/api/chat")
def chat():
    data = request.get_json(silent=True)
    message = data.get("message") if isinstance(data, dict) else None
    if not isinstance(message, str) or not message.strip():
        return jsonify(error="'message' must be a non-empty string."), 400
    if len(message) > MAX_MESSAGE_LENGTH:
        return jsonify(error=f"Message is longer than {MAX_MESSAGE_LENGTH} characters."), 400
    return jsonify(bot.reply(message, data.get("context")).to_dict())


@app.get("/health")
def health():
    return jsonify(status="ok")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)))
