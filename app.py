import os
import random
from typing import List, Dict

from flask import Flask, render_template, request, redirect, url_for, session


MAX_NUMBER = 100
ONI_ATTEMPT_LIMIT = 10


app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-secret")


def _init_game(mode: str) -> None:
    """Reset the session for a fresh game in the requested mode."""
    session["mode"] = mode
    session["target"] = random.randint(1, MAX_NUMBER)
    session["history"] = []
    session["game_over"] = False
    session["praise"] = None
    session["forced_fail"] = False
    session["forced_message"] = None


def _praise_by_attempts(attempts: int) -> str:
    """Return the correct compliment for the number of attempts."""
    if attempts <= 10:
        return "君は天才だ！"
    if attempts <= 15:
        return "素晴らしい！"
    return "よく頑張った！"


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/mode/<mode>")
def select_mode(mode: str):
    if mode not in {"normal", "oni"}:
        return redirect(url_for("index"))
    _init_game(mode)
    return redirect(url_for("game"))


@app.route("/game", methods=["GET", "POST"])
def game():
    mode = session.get("mode")
    if not mode:
        return redirect(url_for("index"))

    error = None
    history: List[Dict[str, str]] = session.get("history", [])
    praise = session.get("praise")
    game_over = session.get("game_over", False)
    forced_fail = session.get("forced_fail", False)
    forced_message = session.get("forced_message")
    latest_feedback = history[-1]["response"] if history else None

    if request.method == "POST" and not game_over:
        action = request.form.get("action", "guess")
        if action == "giveup":
            game_over = True
            forced_fail = True
            forced_message = "あきらめちゃった…また挑戦してね！"
            session["game_over"] = True
            session["forced_fail"] = True
            session["forced_message"] = forced_message
            session["praise"] = None
        else:
            guess_raw = request.form.get("guess", "").strip()
            if not guess_raw.isdigit():
                error = "1～100の数字を入れてね。"
            else:
                guess = int(guess_raw)
                if not 1 <= guess <= MAX_NUMBER:
                    error = "1～100の数字を入れてね。"
                else:
                    target = session["target"]

                    if guess < target:
                        feedback = "もっと大きい数字だよ！"
                    elif guess > target:
                        feedback = "もっと小さい数字だよ！"
                    else:
                        feedback = "ピンポーン！正解！"

                    history.append({"guess": guess, "response": feedback})
                    session["history"] = history
                    latest_feedback = feedback

                    if guess == target:
                        game_over = True
                        praise = _praise_by_attempts(len(history))
                        forced_message = None
                        session["game_over"] = True
                        session["praise"] = praise
                        session["forced_message"] = None
                        session["forced_fail"] = False
                    elif mode == "oni" and len(history) >= ONI_ATTEMPT_LIMIT:
                        game_over = True
                        forced_fail = True
                        forced_message = "残念！もう一度チャレンジしよう！"
                        session["game_over"] = True
                        session["forced_fail"] = True
                        session["forced_message"] = forced_message
                        session["praise"] = None

    remaining_attempts = None
    if mode == "oni":
        remaining_attempts = ONI_ATTEMPT_LIMIT - len(history)
        if remaining_attempts < 0:
            remaining_attempts = 0

    return render_template(
        "game.html",
        mode=mode,
        error=error,
        history=history,
        latest_feedback=latest_feedback,
        praise=praise,
        game_over=game_over,
        forced_fail=forced_fail,
        forced_message=forced_message,
        remaining_attempts=remaining_attempts,
        max_number=MAX_NUMBER,
        attempt_limit=ONI_ATTEMPT_LIMIT,
    )


if __name__ == "__main__":
    app.run(debug=True)
