from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from datetime import datetime
import smtplib
import os
import json
import threading
from email.message import EmailMessage

load_dotenv()

app = Flask(__name__)

HISTORY_FILE = "partidas_nimm.json"


def best_move(stones):

    if stones <= 1:
        return 1

    if stones % 3 == 0:
        return 2
    elif stones % 3 == 2:
        return 1
    else:
        return 1


def save_game(username, winner, moves):

    game = {
        "fecha": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "usuario": username,
        "ganador": winner,
        "movimientos": moves
    }

    history = []

    if os.path.exists(HISTORY_FILE):

        with open(HISTORY_FILE, "r", encoding="utf-8") as file:

            try:
                history = json.load(file)

            except:
                history = []

    history.append(game)

    with open(HISTORY_FILE, "w", encoding="utf-8") as file:
        json.dump(history, file, indent=4, ensure_ascii=False)


def send_winner_email(username, moves):

    email_user = os.getenv("EMAIL_USER")
    email_password = os.getenv("EMAIL_PASSWORD")
    email_to = os.getenv("EMAIL_TO")

    if not email_user or not email_password:
        print("Variables EMAIL no configuradas")
        return

    msg = EmailMessage()

    msg["Subject"] = "Ganaron a NIMM"
    msg["From"] = email_user
    msg["To"] = email_to

    body = f"""
Un usuario ha ganado a la IA en NIMM.

Usuario:
{username}

Movimientos:
{json.dumps(moves, indent=4, ensure_ascii=False)}
"""

    msg.set_content(body)

    try:

        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as smtp:

            smtp.login(email_user, email_password)
            smtp.send_message(msg)

            print("Email enviado correctamente")

    except Exception as e:
        print("Error enviando email:", e)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/ai-move", methods=["POST"])
def ai_move():

    data = request.json

    stones = int(data.get("stones", 20))

    move = best_move(stones)

    if move > stones:
        move = 1

    return jsonify({
        "move": move
    })


@app.route("/save-game", methods=["POST"])
def save_game_route():

    data = request.json

    username = data.get("username", "Usuario")
    winner = data.get("winner", "Desconocido")
    moves = data.get("moves", [])

    save_game(username, winner, moves)

    if winner == "Usuario":

        threading.Thread(
            target=send_winner_email,
            args=(username, moves)
        ).start()

    return jsonify({
        "status": "ok"
    })


@app.route("/history")
def history():

    if not os.path.exists(HISTORY_FILE):
        return jsonify([])

    with open(HISTORY_FILE, "r", encoding="utf-8") as file:
        return jsonify(json.load(file))


if __name__ == "__main__":
    app.run(debug=True)
