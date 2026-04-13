import os
import psycopg2
from psycopg2.extras import RealDictCursor
from flask import Flask, request, jsonify, render_template

app = Flask(__name__)


def get_db_connection():
    return psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        user=os.getenv("POSTGRES_USER", "postgres"),
        password=os.getenv("POSTGRES_PASSWORD", ""),
        dbname=os.getenv("POSTGRES_DATABASE", "music_playlist_pg_db"),
    )


def init_db():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS music (
            id SERIAL PRIMARY KEY,
            title VARCHAR(200) NOT NULL,
            artist VARCHAR(200) NOT NULL,
            genre VARCHAR(100),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    cur.close()
    conn.close()


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/music", methods=["GET"])
def list_music():
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM music ORDER BY created_at DESC")
    songs = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify(songs)


@app.route("/api/music", methods=["POST"])
def add_music():
    data = request.get_json()
    title = data.get("title", "").strip()
    artist = data.get("artist", "").strip()
    genre = data.get("genre", "").strip()

    if not title or not artist:
        return jsonify({"error": "Title and artist are required"}), 400

    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute(
        "INSERT INTO music (title, artist, genre) VALUES (%s, %s, %s) RETURNING *",
        (title, artist, genre),
    )
    song = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()
    return jsonify(song), 201


@app.route("/api/music/<int:song_id>", methods=["DELETE"])
def remove_music(song_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM music WHERE id = %s RETURNING id", (song_id,))
    deleted = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()

    if not deleted:
        return jsonify({"error": "Song not found"}), 404
    return jsonify({"message": "Song removed successfully"})


with app.app_context():
    init_db()

if __name__ == "__main__":
    app.run(debug=True, port=5000)
