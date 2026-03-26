import os
import uuid
import sqlite3
from datetime import datetime
from functools import wraps
from flask import Flask, request, redirect, session, render_template_string, send_from_directory, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "notes_hub_pro_final_2026"

# Configuration
UPLOAD_FOLDER = "uploads"
ALLOWED_EXTENSIONS = {"pdf", "docx", "pptx", "zip", "jpg", "png", "jpeg", "txt"}
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
DB_NAME = "notes_pro_v5.db" 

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

init_db()

# ---------- AUTH HELPER ----------
def login_required(f):
    @wraps(f)
    def wrap(*args, **kwargs):
        if "user" not in session: return redirect("/")
        return f(*args, **kwargs)
    return wrap

# ---------- THEME: MIDNIGHT PRO V5 ----------
BASE_UI = """
<!DOCTYPE html>
<html>
<head>
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>Notes Hub Pro</title>
    <script src="https://unpkg.com/lucide@latest"></script>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
        
        :root {
            --primary: #2563eb;
            --bg-body: #f8fafc;
            --header-dark: #0f172a;
            --text-main: #1e293b;
            --text-muted: #94a3b8;
        }

        * { box-sizing: border-box; font-family: 'Plus Jakarta Sans', sans-serif; -webkit-tap-highlight-color: transparent; }
        body { margin: 0; background: var(--bg-body); color: var(--text-main); padding-bottom: 90px; }
        
        /* Header */
        .top-nav { background: var(--header-dark); padding: 25px 20px 45px 20px; text-align: center; position: sticky; top: 0; z-index: 100; }
        .logo { font-weight: 800; font-size: 22px; color: #ffffff; margin: 0; display: flex; align-items: center; justify-content: center; gap: 10px; }
        
        .container { max-width: 550px; margin: auto; padding: 0 15px; }

        /* Modern Search Bar */
        .search-container { margin: -28px auto 25px; position: relative; z-index: 101; padding: 0 5px; }
        .search-wrapper { position: relative; display: flex; align-items: center; max-width: 500px; margin: auto; }
        .search-icon { position: absolute; left: 18px; color: var(--text-muted); width: 18px; height: 18px; pointer-events: none; }
        .search-box { 
            width: 100%; padding: 16px 16px 16px 48px; border-radius: 20px; border: 1px solid rgba(226, 232, 240, 0.8); 
            outline: none; background: #ffffff; font-size: 15px; font-weight: 500; 
            box-shadow: 0 10px 25px -5px rgba(0,0,0,0.08); transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        }
        .search-box:focus { border-color: var(--primary); box-shadow: 0 10px 30px -5px rgba(37, 99, 235, 0.2); background: #fff; transform: translateY(-1px); }

        /* Dept Scroll */
        .dept-scroll { display: flex; gap: 10px; overflow-x: auto; padding-bottom: 15px; scrollbar-width: none; }
        .dept-scroll::-webkit-scrollbar { display: none; }
        .dept-pill { padding: 10px 20px; background: white; border-radius: 14px; text-decoration: none; color: var(--text-muted); font-size: 13px; font-weight: 700; white-space: nowrap; transition: 0.3s; box-shadow: 0 2px 5px rgba(0,0,0,0.02); border: 1px solid #f1f5f9; }
        .dept-pill.active { background: var(--primary); color: white; border-color: var(--primary); box-shadow: 0 8px 15px rgba(37,99,235,0.25); }

        /* Cards */
        .note-card { background: white; border-radius: 24px; padding: 22px; margin-bottom: 20px; box-shadow: 0 4px 15px rgba(0,0,0,0.04); border: 1px solid #f1f5f9; }
        .dept-badge { font-size: 10px; font-weight: 800; padding: 4px 10px; border-radius: 6px; background: #eff6ff; color: var(--primary); text-transform: uppercase; }
        .note-title { font-size: 18px; margin: 15px 0 8px 0; font-weight: 800; }
        
        .btn-download { display: flex; align-items: center; justify-content: center; gap: 10px; background: var(--header-dark); color: white; text-decoration: none; padding: 14px; border-radius: 16px; font-weight: 700; font-size: 14px; margin: 15px 0; }
        
        /* Bottom Nav */
        .bottom-nav { position: fixed; bottom: 0; width: 100%; background: rgba(255, 255, 255, 0.95); display: flex; justify-content: space-around; padding: 12px 0; border-top: 1px solid #e2e8f0; backdrop-filter: blur(12px); z-index: 1000; }
        .nav-link { text-decoration: none; color: #94a3b8; display: flex; flex-direction: column; align-items: center; transition: 0.3s; }
        .nav-link.active { color: var(--primary); }
        .nav-link i { width: 26px; height: 26px; margin-bottom: 4px; }
        .nav-text { font-size: 10px; font-weight: 800; text-transform: uppercase; }
        
        input, textarea, select { width: 100%; padding: 15px; border: 1px solid #e2e8f0; border-radius: 16px; background: #f8fafc; font-size: 15px; margin-bottom: 12px; outline: none; }
        .btn-submit { width: 100%; padding: 16px; border: none; background: var(--primary); color: white; border-radius: 16px; font-weight: 700; box-shadow: 0 8px 16px rgba(37,99,235,0.2); }
    </style>
</head>
<body>
"""

FOOTER_SCRIPTS = """<script>lucide.createIcons();</script></body></html>"""

# ---------- ROUTES ----------

@app.route("/")
def index():
    if "user" in session: return redirect("/home")
    return render_template_string(BASE_UI + """
    <div style="height: 100vh; display: flex; align-items: center; justify-content: center; padding: 25px; background: #0f172a;">
        <div class="note-card" style="width: 100%; max-width: 380px; text-align: center;">
            <i data-lucide="folder-key" style="width: 48px; height: 48px; color: #2563eb; margin: auto auto 15px;"></i>
            <h2 style="font-weight: 800;">Notes Hub Pro</h2>
            <form action="/login" method="POST">
                <input name="username" placeholder="Username" required>
                <input type="password" name="password" placeholder="Password" required>
                <button class="btn-submit">Sign In</button>
            </form>
            <p style="font-size:14px; margin-top: 20px;">New? <a href="/signup" style="color: #2563eb; font-weight: 700; text-decoration: none;">Register</a></p>
        </div>
    </div>""" + FOOTER_SCRIPTS)

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        try:
            conn = get_db()
            conn.execute("INSERT INTO users (username, password) VALUES (?, ?)", (request.form["username"], generate_password_hash(request.form["password"])))
            conn.commit()
            return redirect("/")
        except:
    return render_template_string(BASE_UI + """
    <div class="container">
        <div class="note-card" style="margin-top:50px; text-align:center;">
            <h3 style="color:red;">Username already exists ⚠️</h3>
            <a href="/signup" style="color:#2563eb; font-weight:700;">Try again</a>
        </div>
    </div>
    """ + FOOTER_SCRIPTS)
    return render_template_string(BASE_UI + """<div class="container"><div class="note-card" style="margin-top:50px;"><h2>Create Account</h2><form method="POST"><input name="username" placeholder="Username"><input type="password" name="password" placeholder="Password"><button class="btn-submit">Register Now</button></form></div></div>""" + FOOTER_SCRIPTS)

@app.route("/login", methods=["POST"])
def login():
    u, p = request.form["username"], request.form["password"]
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE username=?", (u,)).fetchone()
    if user and check_password_hash(user["password"], p):
        session["user"] = u
        return redirect("/home")
    return "Login Failed"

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
    html += f"""
    <div class="search-container">
        <form action="/home" method="GET" class="search-wrapper">
            <i data-lucide="search" class="search-icon"></i>
            <input name="q" class="search-box" placeholder="Search topics or subjects..." value="{q}">
            <input type="hidden" name="dept" value="{dept}">
        </form>
    </div>
    <div class="dept-scroll">
        {" ".join([f'<a href="/home?dept={d}&q={q}" class="dept-pill {"active" if dept == d else ""}">{d}</a>' for d in depts])}
    </div>
    """
    
    for n in notes:
        comments = conn.execute("SELECT * FROM comments WHERE post_id = ?", (n['id'],)).fetchall()
        html += f"""
        <div class="note-card">
            <span class="dept-badge">{n['department']}</span>
            <h3 class="note-title">{n['title']}</h3>
            <p class="note-desc">{n['description']}</p>
            <a href="/download/{n['file_name']}" class="btn-download"><i data-lucide="arrow-down-to-line"></i> Download</a>
            <div style="font-size:11px; color:var(--text-muted); margin-bottom:15px;">By <b>{n['author']}</b> • {n['created_at']}</div>
            <div style="border-top:1px solid #f1f5f9; padding-top:12px;">
                {"".join([f'<div style="font-size:12px; margin-bottom:5px;"><b>{c["author"]}:</b> {c["text"]}</div>' for c in comments])}
                <form action="/comment/{n['id']}" method="POST" style="display:flex; gap:8px; margin-top:10px;">
                    <input name="text" placeholder="Add a comment..." style="margin:0; padding:10px; font-size:12px; border-radius:12px;" required>
                    <button style="width:40px; background:var(--primary); color:white; border:none; border-radius:12px;"><i data-lucide="send" style="width:14px;"></i></button>
                </form>
            </div>
        </div>"""
        
    html += f"""</div>
    <div class="bottom-nav">
        <a href="/home" class="nav-link active"><i data-lucide="home"></i><span class="nav-text">Home</span></a>
        <a href="/upload" class="nav-link"><i data-lucide="plus-square"></i><span class="nav-text">Upload</span></a>
        <a href="/profile" class="nav-link"><i data-lucide="user-circle"></i><span class="nav-text">Profile</span></a>
    </div>""" + FOOTER_SCRIPTS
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
    return render_template_string(BASE_UI + f"""
    <div class="top-nav"><p class="logo"><i data-lucide="upload"></i> Share Resource</p></div>
    <div class="container" style="margin-top:20px;">
        <div class="note-card">
            <form method="POST" enctype="multipart/form-data">
                <input name="title" placeholder="Subject Title" required>
                <select name="dept" required>
                    <option value="">Choose Department</option>
                    {" ".join([f'<option value="{d}">{d}</option>' for d in depts])}
                </select>
                <textarea name="description" placeholder="Short detail..." rows="3"></textarea>
                <input type="file" name="file" required>
                <button class="btn-submit">Publish Notes</button>
            </form>
        </div>
    </div>
    <div class="bottom-nav">
        <a href="/home" class="nav-link"><i data-lucide="home"></i><span class="nav-text">Home</span></a>
        <a href="/upload" class="nav-link active"><i data-lucide="plus-square"></i><span class="nav-text">Upload</span></a>
        <a href="/profile" class="nav-link"><i data-lucide="user-circle"></i><span class="nav-text">Profile</span></a>
    </div>""" + FOOTER_SCRIPTS)

@app.route("/comment/<int:post_id>", methods=["POST"])
@login_required
def comment(post_id):
    conn = get_db()
    conn.execute("INSERT INTO comments (post_id, author, text, created_at) VALUES (?,?,?,?)", (post_id, session["user"], request.form["text"], "now"))
    conn.commit()
    conn.close()
    return redirect("/home")

@app.route("/download/<f>")
@login_required
def download(f):
    return send_from_directory(app.config["UPLOAD_FOLDER"], f, as_attachment=True)

@app.route("/profile")
@login_required
def profile():
    return render_template_string(BASE_UI + f"""
    <div class="top-nav"><p class="logo">My Account</p></div>
    <div class="container" style="margin-top:20px; text-align:center;">
        <div class="note-card" style="padding: 40px 20px;">
            <i data-lucide="shield-check" style="width:60px; height:60px; color:var(--primary); margin: auto auto 15px;"></i>
            <h2 style="font-weight: 800;">{session['user']}</h2>
            <p style="color:var(--text-muted); font-size:14px; margin-bottom:25px;">Official Student Access</p>
            <a href="/logout" style="color:#ef4444; font-weight:700; text-decoration:none; padding: 12px 30px; border: 2px solid #fee2e2; border-radius: 15px; display: inline-block;">Log Out Account</a>
        </div>
    </div>
    <div class="bottom-nav">
        <a href="/home" class="nav-link"><i data-lucide="home"></i><span class="nav-text">Home</span></a>
        <a href="/upload" class="nav-link"><i data-lucide="plus-square"></i><span class="nav-text">Upload</span></a>
        <a href="/profile" class="nav-link active"><i data-lucide="user-circle"></i><span class="nav-text">Profile</span></a>
    </div>""" + FOOTER_SCRIPTS)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

import os

if __name__ == "__main__":
    os.makedirs("uploads", exist_ok=True)
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
