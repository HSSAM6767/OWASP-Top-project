import os, sqlite3
from functools import wraps
from flask import Flask, request, jsonify, session, abort
from werkzeug.security import generate_password_hash, check_password_hash
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("APP_SECRET_KEY", "local-only-change-this"),
    DEBUG=False,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=False,  # Set True when deployed with HTTPS
    SESSION_COOKIE_SAMESITE="Lax",
)
limiter = Limiter(get_remote_address, app=app, default_limits=[])
DB = os.environ.get("TASK_DB", "tasks.db")

def connect():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    return db

def init_db():
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE, password_hash TEXT);
        CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY, owner_id INTEGER, title TEXT);
        """)

def logged_in(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session: abort(401)
        return fn(*args, **kwargs)
    return wrapper

@app.post("/register")
def register():
    data=request.get_json(silent=True) or {}
    if not data.get("username") or not data.get("password"):
        return jsonify(error="Username and password required"),400
    try:
        with connect() as db:
            db.execute("INSERT INTO users(username,password_hash) VALUES(?,?)",
                       (data["username"],generate_password_hash(data["password"])))
    except sqlite3.IntegrityError:
        return jsonify(error="Username already exists"),409
    return jsonify(message="Registered"),201

@app.post("/login")
@limiter.limit("5 per minute")
def login():
    data=request.get_json(silent=True) or {}
    with connect() as db:
        user=db.execute("SELECT * FROM users WHERE username=?",(data.get("username",""),)).fetchone()
    if user is None or not check_password_hash(user["password_hash"],data.get("password","")):
        return jsonify(error="Invalid username or password"),401
    session.clear()
    session["user_id"]=user["id"]
    return jsonify(message="Logged in")

@app.post("/tasks")
@logged_in
def create_task():
    title=(request.get_json(silent=True) or {}).get("title","")
    if not title: return jsonify(error="Title required"),400
    with connect() as db:
        cur=db.execute("INSERT INTO tasks(owner_id,title) VALUES(?,?)",(session["user_id"],title))
    return jsonify(id=cur.lastrowid,title=title),201

@app.get("/tasks/<int:task_id>")
@logged_in
def get_task(task_id):
    # A01: verify ownership as well as the task ID.
    with connect() as db:
        task=db.execute("SELECT id,title FROM tasks WHERE id=? AND owner_id=?",
                        (task_id,session["user_id"])).fetchone()
    if task is None: abort(404)
    return jsonify(dict(task))

@app.get("/users")
@logged_in
def find_user():
    # A05: user input is passed as a parameter, not joined into SQL.
    username=request.args.get("username","")
    with connect() as db:
        rows=db.execute("SELECT id,username FROM users WHERE username=?",(username,)).fetchall()
    return jsonify(users=[dict(r) for r in rows],count=len(rows))

@app.get("/health")
def health():
    return jsonify(status="ok",debug=app.config["DEBUG"])

@app.errorhandler(500)
def server_error(error):
    app.logger.exception("Unexpected server error")
    return jsonify(error="Something went wrong"),500

if __name__=="__main__":
    init_db()
    app.run(debug=False)
