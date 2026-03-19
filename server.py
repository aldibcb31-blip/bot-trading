from flask import Flask, jsonify
import threading
import bot

app = Flask(__name__)

bot_thread_started = False

@app.route("/")
def home():
    return jsonify({"status": "online"})

@app.route("/start")
def start_bot():
    global bot_thread_started

    if bot_thread_started:
        return jsonify({"message": "Bot already running"})

    thread = threading.Thread(target=bot.run_bot)
    thread.start()

    bot_thread_started = True

    return jsonify({"message": "Bot started"})

@app.route("/status")
def status():
    return jsonify({
        "bot_running": bot_thread_started
    })

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)