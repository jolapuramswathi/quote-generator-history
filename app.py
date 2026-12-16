
from flask import Flask, render_template
import sqlite3
import requests
from datetime import datetime

app = Flask(__name__)

DATABASE = "quotes.db"
API_URL = "https://dummyjson.com/quotes/random"


def get_db():
    return sqlite3.connect(DATABASE)


def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT NOT NULL UNIQUE,
            author TEXT NOT NULL,
            fetched_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def get_history():
    conn = get_db()
    conn.row_factory = sqlite3.Row

    quotes = conn.execute("""
        SELECT * FROM history
        ORDER BY id DESC
        LIMIT 10
    """).fetchall()

    conn.close()
    return quotes


@app.route("/")
def home():
    return render_template(
        "index.html",
        history=get_history()
    )


@app.route("/new-quote", methods=["POST"])
def new_quote():
    quote = None
    message = ""

    try:
        response = requests.get(API_URL, timeout=5)
        response.raise_for_status()

        data = response.json()

        quote_text = data.get("quote")
        author = data.get("author")

        if not quote_text or not author:
            raise ValueError("Invalid quote received")

        conn = get_db()

        cursor = conn.execute("""
            INSERT OR IGNORE INTO history
            (text, author, fetched_at)
            VALUES (?, ?, ?)
        """, (
            quote_text,
            author,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))

        conn.commit()
        conn.close()

        quote = {
            "text": quote_text,
            "author": author
        }

        if cursor.rowcount == 1:
            message = "New quote fetched and saved!"
        else:
            message = "This quote is already in your history."

    except (requests.RequestException, ValueError) as error:
        message = "Sorry! Could not fetch a quote. Please try again."

    return render_template(
        "index.html",
        quote=quote,
        message=message,
        history=get_history()
    )


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
