import os
import uuid
import sqlite3
from datetime import datetime
from functools import wraps
from flask import Flask, request, redirect, session, render_template_string, send_from_directory, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "notes_hub_secure"

UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
DB_NAME = "notes.db"

# ---------- DB ----------
def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT)")
    conn.execute("CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY, author TEXT, title TEXT, description TEXT, department TEXT, file_name TEXT, created_at TEXT)")
    conn.commit()
    conn.close()

init_db()

# ---------- AUTH ----------
def login_required(f):
    @wraps(f)
    def wrap(*args, **kwargs):
        if "user" not in session:
            return redirect("/")
        return f(*args, **kwargs)
    return wrap

# ---------- UI ----------
BASE = """
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Notes Hub</title>
<style>
body{font-family:sans-serif;background:#f1f5f9;margin:0}
.container{max-width:500px;margin:auto;padding:20px}
.card{background:white;padding:20px;border-radius:15px;margin-top:20px}
input,textarea,select{width:100%;padding:10px;margin:8px 0;border-radius:10px;border:1px solid #ccc}
button{width:100%;padding:12px;background:#2563eb;color:white;border:none;border-radius:10px}
a{text-decoration:none;color:#2563eb}
</style>
</head>
<body>
"""

FOOT = "</body></html>"

# ---------- ROUTES ----------

@app.route("/")
def index():
    return render_template_string(BASE + """
    <div class="container">
        <div class="card">
            <h2>Login</h2>
            <form action="/login" method="POST">
                <input name="username" placeholder="Username" required>
                <input type="password" name="password" placeholder="Password" required>
                <button>Login</button>
            </form>
            <p>New? <a href="/signup">Create account</a></p>
        </div>
    </div>
    """ + FOOT)

@app.route("/signup", methods=["GET","POST"])
def signup():
    if request.method == "POST":
        try:
            conn = get_db()
            conn.execute("INSERT INTO users (username,password) VALUES (?,?)",
                         (request.form["username"],
                          generate_password_hash(request.form["password"])))
            conn.commit()
            return redirect("/")
        except:
            return redirect("/signup")

    return render_template_string(BASE + """
    <div class="container">
        <div class="card">
            <h2>Signup</h2>
            <form method="POST">
                <input name="username" required placeholder="Username">
                <input type="password" name="password" required placeholder="Password">
                <button>Create</button>
            </form>
            <a href="/">Back</a>
        </div>
    </div>
    """ + FOOT)

@app.route("/login", methods=["POST"])
def login():
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE username=?",
                        (request.form["username"],)).fetchone()

    if user and check_password_hash(user["password"], request.form["password"]):
        session["user"] = user["username"]
        return redirect("/home")

    return redirect("/")

@app.route("/home")
@login_required
def home():
    conn = get_db()
    notes = conn.execute("SELECT * FROM notes ORDER BY id DESC").fetchall()

    html = BASE + '<div class="container"><h2>Notes</h2><a href="/upload">Upload</a><br><br>'

    for n in notes:
        html += f"""
        <div class="card">
            <h3>{n['title']}</h3>
            <p>{n['description']}</p>
            <a href="/download/{n['file_name']}">Download</a>
        </div>
        """

    html += '<br><a href="/logout">Logout</a></div>' + FOOT
    return html

@app.route("/upload", methods=["GET","POST"])
@login_required
def upload():
    if request.method == "POST":
        f = request.files["file"]
        fname = str(uuid.uuid4()) + "_" + secure_filename(f.filename)
        f.save(os.path.join(app.config["UPLOAD_FOLDER"], fname))

        conn = get_db()
        conn.execute("INSERT INTO notes (author,title,description,department,file_name,created_at) VALUES (?,?,?,?,?,?)",
                     (session["user"], request.form["title"],
                      request.form["description"], request.form["dept"],
                      fname, datetime.now().strftime("%d %b")))
        conn.commit()

        return redirect("/home")

    return render_template_string(BASE + """
    <div class="container">
        <div class="card">
            <h2>Upload</h2>
            <form method="POST" enctype="multipart/form-data">
                <input name="title" placeholder="Title">
                <textarea name="description"></textarea>
                <select name="dept">
                    <option>CSE</option><option>IT</option>
                </select>
                <input type="file" name="file">
                <button>Upload</button>
            </form>
        </div>
    </div>
    """ + FOOT)

@app.route("/download/<f>")
@login_required
def download(f):
    return send_from_directory(app.config["UPLOAD_FOLDER"], f, as_attachment=True)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ---------- RUN ----------
if __name__ == "__main__":
    os.makedirs("uploads", exist_ok=True)
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
