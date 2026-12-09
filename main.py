import os
import sqlite3
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "privyspace.db"
SECRET_KEY = os.getenv("SECRET_KEY", "change-this-secret-key-before-deployment")
ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = 60

app = FastAPI(title="PrivySpace API", version="1.0.0")
security = HTTPBearer(auto_error=False)


class UserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    email: str = Field(min_length=5, max_length=120)
    password: str = Field(min_length=4, max_length=100)


class LoginData(BaseModel):
    email: str
    password: str


class PostCreate(BaseModel):
    content: str = Field(min_length=1, max_length=1000)


def get_db():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    try:
        yield db
    finally:
        db.close()


def init_db():
    with sqlite3.connect(DB_PATH) as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'user'
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                author_id INTEGER,
                author_name TEXT NOT NULL,
                content TEXT NOT NULL,
                likes INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY(author_id) REFERENCES users(id)
            )
        """)
        count = db.execute("SELECT COUNT(*) FROM posts").fetchone()[0]
        if count == 0:
            now = datetime.now(timezone.utc).isoformat()
            db.executemany(
                "INSERT INTO posts (author_name, content, likes, created_at) VALUES (?, ?, ?, ?)",
                [
                    ("Kyle Paolo Bautro", "24/7 batak study, para maka valorant", 4, now),
                    ("Amiel Mortola Nayve", "Hello everyone! Bagsak mong TANAN! Sge tug nako balik.", 2, now),
                ],
            )


# Passwords are hashed before ma save sa SQLite.
def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    hashed = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 200000).hex()
    return salt + "$" + hashed


def verify_password(password: str, stored_password: str) -> bool:
    try:
        salt, saved_hash = stored_password.split("$", 1)
        check_hash = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 200000).hex()
        return secrets.compare_digest(check_hash, saved_hash)
    except ValueError:
        return False


def create_token(user):
    expires = datetime.now(timezone.utc) + timedelta(minutes=TOKEN_EXPIRE_MINUTES)
    payload = {"sub": user["email"], "role": user["role"], "exp": expires}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def user_data(user):
    return {
        "id": user["id"],
        "name": user["name"],
        "email": user["email"],
        "role": user["role"],
    }


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: sqlite3.Connection = Depends(get_db),
):
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Please login first.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        email = payload.get("sub")
        if not email:
            raise jwt.InvalidTokenError("Missing user")
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    if user is None:
        raise HTTPException(status_code=401, detail="User no longer exists.")
    return user


def require_admin(current_user=Depends(get_current_user)):
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Admin access required.")
    return current_user


@app.on_event("startup")
def startup():
    init_db()


@app.get("/api")
def api_home():
    return {"message": "PrivySpace API is running."}


@app.post("/api/auth/register", status_code=201)
def register(data: UserCreate, db: sqlite3.Connection = Depends(get_db)):
    email = data.email.strip().lower()
    if "@" not in email:
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")

    try:
        cursor = db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            (data.name.strip(), email, hash_password(data.password)),
        )
        db.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Email is already registered.")

    user = db.execute("SELECT * FROM users WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return {"message": "Account created successfully.", "user": user_data(user)}


@app.post("/api/auth/login")
def login(data: LoginData, db: sqlite3.Connection = Depends(get_db)):
    user = db.execute(
        "SELECT * FROM users WHERE email = ?", (data.email.strip().lower(),)
    ).fetchone()
    if user is None or not verify_password(data.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Incorrect email or password.")

    return {
        "access_token": create_token(user),
        "token_type": "bearer",
        "user": user_data(user),
    }


@app.get("/api/auth/me")
def my_profile(current_user=Depends(get_current_user)):
    return user_data(current_user)


@app.get("/api/posts")
def get_posts(
    current_user=Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    posts = db.execute("SELECT * FROM posts ORDER BY id DESC").fetchall()
    return [dict(post) for post in posts]


@app.post("/api/posts", status_code=201)
def create_post(
    data: PostCreate,
    current_user=Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    content = data.content.strip()
    if not content:
        raise HTTPException(status_code=400, detail="Post cannot be empty.")

    cursor = db.execute(
        "INSERT INTO posts (author_id, author_name, content, created_at) VALUES (?, ?, ?, ?)",
        (
            current_user["id"],
            current_user["name"],
            content,
            datetime.now(timezone.utc).isoformat(),
        ),
    )
    db.commit()
    post = db.execute("SELECT * FROM posts WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return dict(post)


@app.post("/api/posts/{post_id}/like")
def like_post(
    post_id: int,
    current_user=Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    result = db.execute("UPDATE posts SET likes = likes + 1 WHERE id = ?", (post_id,))
    db.commit()
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Post not found.")
    post = db.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
    return {"likes": post["likes"]}


@app.delete("/api/posts/{post_id}")
def delete_post(
    post_id: int,
    current_user=Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    post = db.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
    if post is None:
        raise HTTPException(status_code=404, detail="Post not found.")
    if post["author_id"] != current_user["id"] and current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="You can only delete your own posts.")
    db.execute("DELETE FROM posts WHERE id = ?", (post_id,))
    db.commit()
    return {"message": "Post deleted."}


@app.get("/api/admin/users")
def get_all_users(
    admin=Depends(require_admin),
    db: sqlite3.Connection = Depends(get_db),
):
    users = db.execute("SELECT id, name, email, role FROM users ORDER BY id").fetchall()
    return [dict(user) for user in users]

app.mount("/", StaticFiles(directory=BASE_DIR, html=True), name="frontend")
