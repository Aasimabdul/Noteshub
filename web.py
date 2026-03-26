import os
import uuid
import sqlite3
from datetime import datetime
from functools import wraps
from flask import Flask, request, redirect, session, render_template_string, send_from_directory, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "notes_hub_render_secure_2026")

# Configuration for Render
UPLOAD_FOLDER = "uploads"
ALLOWED_EXTENSIONS = {"pdf", "docx", "pptx", "zip", "jpg", "png", "jpeg", "txt"}
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
# Database path
DB_NAME = "notes_pro_render.db" 

# ---------- DATABASE SETUP ----------
def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT)")
    conn.execute("CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY, author TEXT, title TEXT, description TEXT, department TEXT, file_name TEXT, created_at TEXT)")
    conn.execute("CREATE TABLE IF NOT EXISTS comments (id INTEGER PRIMARY KEY, post_id INTEGER, author TEXT, text TEXT, created_at TEXT)")
    conn.commit()
    conn.close()

# Initialize DB on startup
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)
init_db()

# ---------- AUTH HELPER ----------
def login_required(f):
    @wraps(f)
    def wrap(*args, **kwargs):
        if "user" not in session: return redirect("/")
        return f(*args, **kwargs)
    return wrap

# ---------- THEME: PRO SLATE & INDIGO ----------
BASE_UI = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>Notes Hub Pro</title>
    <script src="https://unpkg.com/lucide@latest"></script>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
        :root { --primary: #6366f1; --bg-body: #f8fafc; --header-bg: #0f172a; --text-dark: #0f172a; --text-light: #64748b; }
        * { box-sizing: border-box; font-family: 'Plus Jakarta Sans', sans-serif; -webkit-tap-highlight-color: transparent; }
        body { margin: 0; background: var(--bg-body); color: var(--text-dark); padding-bottom: 90px; }
        .top-nav { background: var(--header-bg); padding: 25px 20px 50px 20px; text-align: center; position: sticky; top: 0; z-index: 100; box-shadow: 0 4px 20px rgba(0,0,0,0.1); }
        .logo { font-weight: 800; font-size: 22px; color: #ffffff; margin: 0; display: flex; align-items: center; justify-content: center; gap: 10px; }
        .container { max-width: 550px; margin: auto; padding: 0 15px; }
        .search-container { margin: -30px auto 25px; position: relative; z-index: 101; padding: 0 5px; }
        .search-wrapper { position: relative; display: flex; align-items: center; max-width: 500px; margin: auto; }
        .search-icon { position: absolute; left: 20px; color: var(--text-light); width: 18px; height: 18px; }
        .search-box { width: 100%; padding: 18px 20px 18px 55px; border-radius: 20px; border: 1px solid rgba(226, 232, 240, 0.8); outline: none; background: #ffffff; font-size: 16px; box-shadow: 0 15px 35px -5px rgba(0,0,0,0.1); transition: 0.3s; }
        .search-box:focus { border-color: var(--primary); box-shadow: 0 15px 40px -5px rgba(99, 102, 241, 0.2); transform: translateY(-2px); }
        .dept-scroll { display: flex; gap: 10px; overflow-x: auto; padding-bottom: 15px; scrollbar-width: none; }
        .dept-scroll::-webkit-scrollbar { display: none; }
        .dept-pill { padding: 10px 20px; background: white; border-radius: 14px; text-decoration: none; color: var(--text-light); font-size: 13px; font-weight: 700; white-space: nowrap; border: 1px solid #f1f5f9; }
        .dept-pill.active { background: var(--primary); color: white; border-color: var(--primary); box-shadow: 0 8px 15px rgba(99, 102, 241, 0.25); }
        .note-card { background: white; border-radius: 24px; padding: 22px; margin-bottom: 20px; box-shadow: 0 4px 15px rgba(0,0,0,0.04); border: 1px solid #f1f5f9; }
        .dept-badge { font-size: 10px; font-weight: 800; padding: 5px 12px; border-radius: 8px; background: #f5f3ff; color: var(--primary); text-transform: uppercase; }
        .btn-download { display: flex; align-items: center; justify-content: center; gap: 10px; background: var(--header-bg); color: white; text-decoration: none; padding: 14px; border-radius: 16px; font-weight: 700; font-size: 14px; margin: 15px 0; }
        .bottom-nav { position: fixed; bottom: 0; width: 100%; background: rgba(255, 255, 255, 0.95); display: flex; justify-content: space-around; padding: 12px 0; border-top: 1px solid #e2e8f0; backdrop-filter: blur(12px); z-index: 1000; }
        .nav-link { text-decoration: none; color: #94a3b8; display: flex; flex-direction: column; align-items: center; }
        .nav-link.active { color: var(--primary); }
        .nav-link i { width: 24px; height: 24px; margin-bottom: 4px; }
        .nav-text { font-size: 10px; font-weight: 800; text-transform: uppercase; }
        input, textarea, select { width: 100%; padding: 15px; border: 1px solid #e2e8f0; border-radius: 16px; background: #f8fafc; font-size: 15px; margin-bottom: 15px; outline: none; }
        .btn-submit { width: 100%; padding: 16px; border: none; background: var(--primary); color: white; border-radius: 16px; font-weight: 700; cursor: pointer; }
    </style>
</head>
<body>
"""

FOOTER = """<script>lucide.createIcons();</script></body></html>"""

# ---------- ROUTES ----------

@app.route("/")
def index():
    if "user" in session: return redirect("/home")
    return render_template_string(BASE_UI + """
    <div style="height: 100vh; display: flex; align-items: center; justify-content: center; padding: 25px; background: #0f172a;">
        <div class="note-card" style="width: 100%; max-width: 380px; text-align: center;">
            <i data-lucide="book-check" style="width: 50px; height: 50px; color: #6366f1; margin: 0 auto 15px;"></i>
            <h2 style="font-weight: 800;">Notes Hub Pro</h2>
            <form action="/login" method="POST">
                <input name="username" placeholder="Username" required>
                <input type="password" name="password" placeholder="Password" required>
                <button class="btn-submit">Login</button>
            </form>
            <p style="font-size:14px; margin-top: 15px;">New? <a href="/signup" style="color:#6366f1; font-weight:700; text-decoration:none;">Join Hub</a></p>
        </div>
    </div>""" + FOOTER)

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        try:
            conn = get_db()
            conn.execute("INSERT INTO users (username, password) VALUES (?, ?)", (request.form["username"], generate_password_hash(request.form["password"])))
            conn.commit()
            return redirect("/")
        except: return "User exists."
    return render_template_string(BASE_UI + """<div class="container" style="margin-top:50px;"><div class="note-card"><h2>Sign Up</h2><form method="POST"><input name="username" placeholder="Choose Username"><input type="password" name="password" placeholder="Password"><button class="btn-submit">Create Account</button></form></div></div>""" + FOOTER)

@app.route("/login", methods=["POST"])
def login():
    u, p = request.form["username"], request.form["password"]
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE username=?", (u,)).fetchone()
    if user and check_password_hash(user["password"], p):
        session["user"] = u
        return redirect("/home")
    return redirect("/")

@app.route("/home")
@login_required
def home():
    dept = request.args.get("dept", "All")
    q = request.args.get("q", "")
    conn = get_db()
    query = "SELECT * FROM notes WHERE 1=1"
    params = []
    if dept != "All":
        query += " AND department = ?"
        params.append(dept)
    if q:
        query += " AND (title LIKE ? OR description LIKE ?)"
        params.extend([f"%{q}%", f"%{q}%"])
    notes = conn.execute(query + " ORDER BY id DESC", params).fetchall()
    depts = ["All", "AD", "IT", "CSE", "ECE", "EEE", "MECH"]
    html = BASE_UI + f'<div class="top-nav"><p class="logo"><i data-lucide="book-open"></i> Notes Hub</p></div><div class="container">'
    html += f'<div class="search-container"><form action="/home" method="GET" class="search-wrapper"><i data-lucide="search" class="search-icon"></i><input name="q" class="search-box" placeholder="Search..." value="{q}"><input type="hidden" name="dept" value="{dept}"></form></div>'
    html += '<div class="dept-scroll">' + "".join([f'<a href="/home?dept={d}&q={q}" class="dept-pill {"active" if dept == d else ""}">{d}</a>' for d in depts]) + '</div>'
    for n in notes:
        html += f"""<div class="note-card">
            <span class="dept-badge">{n['department']}</span>
            <h3 style="margin:12px 0 5px 0;">{n['title']}</h3>
            <p style="font-size:14px; color:var(--text-light);">{n['description']}</p>
            <a href="/download/{n['file_name']}" class="btn-download"><i data-lucide="download"></i> Download</a>
            <div style="font-size:11px; color:var(--text-light); text-align:right;">By <b>{n['author']}</b> • {n['created_at']}</div>
        </div>"""
    html += """</div><div class="bottom-nav">
        <a href="/home" class="nav-link active"><i data-lucide="home"></i><span class="nav-text">Home</span></a>
        <a href="/upload" class="nav-link"><i data-lucide="plus-circle"></i><span class="nav-text">Upload</span></a>
        <a href="/profile" class="nav-link"><i data-lucide="user"></i><span class="nav-text">Profile</span></a>
    </div>""" + FOOTER
    conn.close()
    return html

@app.route("/upload", methods=["GET", "POST"])
@login_required
def upload():
    if request.method == "POST":
        f = request.files.get("file")
        if f:
            fname = str(uuid.uuid4())[:8] + "_" + secure_filename(f.filename)
            f.save(os.path.join(app.config["UPLOAD_FOLDER"], fname))
            conn = get_db()
            conn.execute("INSERT INTO notes (author, title, description, department, file_name, created_at) VALUES (?,?,?,?,?,?)",
                         (session["user"], request.form["title"], request.form["description"], request.form["dept"], fname, datetime.now().strftime("%d %b")))
            conn.commit()
            return redirect("/home")
    depts = ["AD", "IT", "CSE", "ECE", "EEE", "MECH"]
    return render_template_string(BASE_UI + f"""<div class="top-nav"><p class="logo"><i data-lucide="upload"></i> Share Resource</p></div><div class="container"><div class="note-card" style="margin-top:20px;"><form method="POST" enctype="multipart/form-data"><input name="title" placeholder="Title" required><select name="dept" required><option value="">Select Dept</option>""" + "".join([f'<option value="{d}">{d}</option>' for d in depts]) + """</select><textarea name="description" placeholder="Details..."></textarea><input type="file" name="file" required><button class="btn-submit">Post Notes</button></form></div></div><div class="bottom-nav"><a href="/home">🏠</a><a href="/upload" class="active">➕</a><a href="/profile">👤</a></div>""" + FOOTER)

@app.route("/download/<f>")
@login_required
def download(f):
    return send_from_directory(app.config["UPLOAD_FOLDER"], f, as_attachment=True)

@app.route("/profile")
@login_required
def profile():
    return render_template_string(BASE_UI + f"""<div class="top-nav"><p class="logo"><i data-lucide="user"></i> Account</p></div><div class="container" style="margin-top:20px; text-align:center;"><div class="note-card" style="padding:40px 20px;"><i data-lucide="user-circle" style="width:60px; height:60px; color:var(--primary); margin-bottom:15px;"></i><h2 style="margin:0;">{session['user']}</h2><a href="/logout" style="color:#ef4444; font-weight:700; text-decoration:none; margin-top:20px; display:inline-block;">Sign Out</a></div></div><div class="bottom-nav"><a href="/home">🏠</a><a href="/upload">➕</a><a href="/profile" class="active">👤</a></div>""" + FOOTER)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# Render looks for the 'app' object. Port is set by Render environment.
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)

