import os
import random
import string
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from database import init_db, get_db

app = Flask(__name__)
app.secret_key = "super-secret-key-change-in-prod"

init_db()


def validate_label(label: str) -> bool:
    return bool(label and label.strip())


@app.route("/")
def index():
    db = get_db()
    passwords = db.execute("SELECT * FROM passwords ORDER BY created_at DESC").fetchall()
    return render_template("index.html", passwords=passwords)


@app.route("/generate", methods=["GET", "POST"])
def generate():
    generated = None
    if request.method == "POST":
        length = int(request.form.get("length", 16))
        use_digits = "digits" in request.form
        use_special = "special" in request.form

        chars = string.ascii_letters
        if use_digits:
            chars += string.digits
        if use_special:
            chars += string.punctuation

        generated = "".join(random.choices(chars, k=length))

    return render_template("generate.html", generated=generated)


@app.route("/save", methods=["POST"])
def save():
    label = request.form.get("label", "").strip()
    login = request.form.get("login", "").strip()
    password = request.form.get("password", "").strip()

    if not validate_label(label):
        flash("Метка (сайт/сервис) не может быть пустой.", "error")
        return redirect(url_for("generate"))
    if not password:
        flash("Пароль не может быть пустым.", "error")
        return redirect(url_for("generate"))

    db = get_db()
    db.execute(
        "INSERT INTO passwords (label, login, password) VALUES (?, ?, ?)",
        (label, login, password),
    )
    db.commit()
    flash(f'Пароль для «{label}» сохранён!', "success")
    return redirect(url_for("index"))


@app.route("/delete/<int:entry_id>", methods=["POST"])
def delete(entry_id):
    db = get_db()
    entry = db.execute("SELECT * FROM passwords WHERE id = ?", (entry_id,)).fetchone()
    if entry is None:
        return render_template("404.html"), 404
    db.execute("DELETE FROM passwords WHERE id = ?", (entry_id,))
    db.commit()
    flash("Запись удалена.", "success")
    return redirect(url_for("index"))


@app.route("/entry/<int:entry_id>")
def detail(entry_id):
    db = get_db()
    entry = db.execute("SELECT * FROM passwords WHERE id = ?", (entry_id,)).fetchone()
    if entry is None:
        return render_template("404.html"), 404
    return render_template("detail.html", entry=entry)


@app.route("/edit/<int:entry_id>", methods=["GET", "POST"])
def edit(entry_id):
    db = get_db()
    entry = db.execute("SELECT * FROM passwords WHERE id = ?", (entry_id,)).fetchone()
    if entry is None:
        return render_template("404.html"), 404

    if request.method == "POST":
        label = request.form.get("label", "").strip()
        login = request.form.get("login", "").strip()
        password = request.form.get("password", "").strip()

        if not validate_label(label):
            flash("Метка не может быть пустой.", "error")
            return render_template("edit.html", entry=entry)

        db.execute(
            "UPDATE passwords SET label=?, login=?, password=? WHERE id=?",
            (label, login, password, entry_id),
        )
        db.commit()
        flash("Запись обновлена.", "success")
        return redirect(url_for("index"))

    return render_template("edit.html", entry=entry)


@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404


if __name__ == "__main__":
    app.run(debug=True)
