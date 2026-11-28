import os
import random
import re

import speech_recognition as sr
from flask import Flask, render_template, request, session

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "local-development-key")

SPOKEN_PASSWORD = "1234"
PASSWORD_PROMPT = "Скажите установленный пароль вслух."
WORD_PROMPTS = [
    ("Скажите Привет на английском!", "hello"),
    ("Скажите До свидания на английском!", "goodbye"),
    ("Скажите Контроллер на английском!", "controller"),
]
DIGIT_WORDS = {
    "zero": "0",
    "one": "1",
    "two": "2",
    "three": "3",
    "four": "4",
    "five": "5",
    "six": "6",
    "seven": "7",
    "eight": "8",
    "nine": "9",
}


def normalize_spoken_text(text):
    words = re.findall(r"[a-z0-9]+", text.lower())
    if words and all(word in DIGIT_WORDS for word in words):
        return "".join(DIGIT_WORDS[word] for word in words)
    return "".join(words)


def transcribe_audio(field_name):
    audio_file = request.files.get(field_name)
    if audio_file is None or not audio_file.filename:
        return None, "Сначала запишите голос."
    if not audio_file.filename.lower().endswith(".wav"):
        return None, "Запись должна быть в формате WAV."

    try:
        recognizer = sr.Recognizer()
        with sr.AudioFile(audio_file.stream) as source:
            audio = recognizer.record(source)
        return recognizer.recognize_google(audio, language="en-US"), None
    except sr.UnknownValueError:
        return None, "Не удалось распознать речь. Попробуйте еще раз."
    except sr.RequestError as error:
        return None, f"Сервис распознавания недоступен: {error}"
    except (ValueError, OSError) as error:
        return None, f"Не удалось прочитать WAV-файл: {error}"


def render_home(new_word_prompt=False, **context):
    if new_word_prompt or "word_answer" not in session:
        session["word_prompt"], session["word_answer"] = random.choice(WORD_PROMPTS)
    return render_template(
        "index.html",
        password_prompt=PASSWORD_PROMPT,
        password_unlocked=session.get("password_unlocked", False),
        word_prompt=session["word_prompt"],
        **context,
    )


@app.route("/", methods=["GET"])
def index():
    return render_home(new_word_prompt=True)


@app.route("/check-password", methods=["POST"])
def check_password():
    recognized, error = transcribe_audio("password_audio")
    if error:
        return render_home(password_error=error)

    password_matches = normalize_spoken_text(recognized) == normalize_spoken_text(SPOKEN_PASSWORD)
    if password_matches:
        session["password_unlocked"] = True
    return render_home(password_recognized=recognized, password_matches=password_matches)


@app.route("/check-word", methods=["POST"])
def check_word():
    recognized, error = transcribe_audio("word_audio")
    if error:
        return render_home(word_error=error)

    word_matches = normalize_spoken_text(recognized) == normalize_spoken_text(session["word_answer"])
    return render_home(word_recognized=recognized, word_matches=word_matches)


@app.route("/instructions")
def instructions():
    session.pop("password_unlocked", None)
    return render_template("instructions.html")


if __name__ == "__main__":
    app.run(debug=True)
