import os
import secrets
import smtplib
from email.message import EmailMessage
from functools import wraps

from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

try:
    import mysql.connector as mysql_connector
except Exception:
    mysql_connector = None


def load_env_file(file_path=".env"):
    if not os.path.exists(file_path):
        return

    with open(file_path, "r", encoding="utf-8") as env_file:
        for raw_line in env_file:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue

            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value


load_env_file()


app = Flask(__name__, template_folder="template", static_folder="static")
app.secret_key = os.getenv("SECRET_KEY") or secrets.token_hex(32)

MAIL_HOST = os.getenv("MAIL_HOST", "smtp.gmail.com")
MAIL_PORT = int(os.getenv("MAIL_PORT", "587"))
MAIL_USER = os.getenv("MAIL_USER", "")
MAIL_PASSWORD = os.getenv("MAIL_PASSWORD","" )
MAIL_SENDER = os.getenv("MAIL_SENDER", MAIL_USER)
APP_BASE_URL = os.getenv("APP_BASE_URL", "").strip()

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "127.0.0.1"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD","" ),
    "database": os.getenv("DB_NAME", "flask_todo"),
}

db_initialized = False


def ensure_db_ready():
    if mysql_connector is None:
        raise RuntimeError(
            "mysql-connector-python is not installed. Run: pip install mysql-connector-python"
        )

    bootstrap_config = DB_CONFIG.copy()
    database_name = bootstrap_config.pop("database")

    connection = mysql_connector.connect(**bootstrap_config)
    cursor = connection.cursor()
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{database_name}`")
    cursor.close()
    connection.close()

    connection = mysql_connector.connect(**DB_CONFIG)
    cursor = connection.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(50) NOT NULL UNIQUE,
            email VARCHAR(120) NOT NULL UNIQUE,
            password_hash VARCHAR(255) NOT NULL,
            is_verified BOOLEAN NOT NULL DEFAULT TRUE,
            verify_token VARCHAR(64) NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    cursor.execute(
        """
        SELECT COUNT(*)
        FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = %s AND TABLE_NAME = 'users' AND COLUMN_NAME = 'is_verified'
        """,
        (DB_CONFIG["database"],),
    )
    has_is_verified = cursor.fetchone()[0] > 0
    if not has_is_verified:
        cursor.execute("ALTER TABLE users ADD COLUMN is_verified BOOLEAN NOT NULL DEFAULT TRUE")

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = %s AND TABLE_NAME = 'users' AND COLUMN_NAME = 'verify_token'
        """,
        (DB_CONFIG["database"],),
    )
    has_verify_token = cursor.fetchone()[0] > 0
    if not has_verify_token:
        cursor.execute("ALTER TABLE users ADD COLUMN verify_token VARCHAR(64) NULL")
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS todos (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT,
            text VARCHAR(255) NOT NULL,
            done BOOLEAN NOT NULL DEFAULT FALSE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            CONSTRAINT fk_todos_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
        """
    )
    cursor.execute(
        """
        SELECT COUNT(*)
        FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = %s AND TABLE_NAME = 'todos' AND COLUMN_NAME = 'user_id'
        """,
        (DB_CONFIG["database"],),
    )
    has_user_id = cursor.fetchone()[0] > 0
    if not has_user_id:
        cursor.execute("ALTER TABLE todos ADD COLUMN user_id INT NULL")

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM information_schema.TABLE_CONSTRAINTS
        WHERE CONSTRAINT_SCHEMA = %s
          AND TABLE_NAME = 'todos'
          AND CONSTRAINT_NAME = 'fk_todos_user'
        """,
        (DB_CONFIG["database"],),
    )
    has_fk = cursor.fetchone()[0] > 0
    if not has_fk:
        cursor.execute(
            """
            ALTER TABLE todos
            ADD CONSTRAINT fk_todos_user
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            """
        )

    connection.commit()
    cursor.close()
    connection.close()


def get_db_connection():
    if mysql_connector is None:
        raise RuntimeError(
            "mysql-connector-python is not installed in the active environment. "
            "Activate the right venv and install it with: pip install mysql-connector-python"
        )
    return mysql_connector.connect(**DB_CONFIG)


def initialize_database_once():
    global db_initialized
    if not db_initialized:
        ensure_db_ready()
        db_initialized = True


@app.before_request
def ensure_database_initialized():
    initialize_database_once()


def get_public_base_url():
    # Prefer explicit configuration when available.
    if APP_BASE_URL:
        return APP_BASE_URL.rstrip("/")

    # Fall back to request host so links work on LAN/router IP as well.
    forwarded_host = request.headers.get("X-Forwarded-Host")
    forwarded_proto = request.headers.get("X-Forwarded-Proto")
    host = forwarded_host or request.host
    scheme = forwarded_proto or request.scheme
    return f"{scheme}://{host}".rstrip("/")


def send_verification_email(recipient_email, token):
    if not MAIL_USER or not MAIL_PASSWORD or not MAIL_SENDER:
        raise RuntimeError("MAIL_USER, MAIL_PASSWORD, and MAIL_SENDER must be configured.")

    verify_url = f"{get_public_base_url()}{url_for('verify_email', token=token)}"

    message = EmailMessage()
    message["Subject"] = "Verify your account"
    message["From"] = MAIL_SENDER
    message["To"] = recipient_email
    message.set_content(
        "\n".join(
            [
                "Welcome.",
                "",
                "Please verify your email by opening this link:",
                verify_url,
                "",
                "If you did not create this account, you can ignore this email.",
            ]
        )
    )

    with smtplib.SMTP(MAIL_HOST, MAIL_PORT) as smtp:
        smtp.starttls()
        smtp.login(MAIL_USER, MAIL_PASSWORD)
        smtp.send_message(message)


def login_required(view_func):
    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return view_func(*args, **kwargs)

    return wrapped_view


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not username or not email or not password:
            flash("All fields are required.", "error")
            return render_template("signup.html")

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT id FROM users WHERE email = %s OR username = %s", (email, username))
        existing_user = cursor.fetchone()
        if existing_user:
            cursor.close()
            connection.close()
            flash("Username or email already exists.", "error")
            return render_template("signup.html")

        password_hash = generate_password_hash(password)
        verify_token = secrets.token_hex(32)
        cursor.execute(
            "INSERT INTO users (username, email, password_hash, is_verified, verify_token) VALUES (%s, %s, %s, %s, %s)",
            (username, email, password_hash, False, verify_token),
        )
        connection.commit()
        cursor.close()
        connection.close()

        try:
            send_verification_email(email, verify_token)
            flash("Account created. Check your Gmail inbox for the verification link.", "success")
        except Exception:
            flash(
                "Account created, but verification email could not be sent. Check MAIL_USER/MAIL_PASSWORD settings.",
                "warning",
            )
        return redirect(url_for("login"))

    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Email and password are required.", "error")
            return render_template("login.html")

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT id, username, password_hash, is_verified FROM users WHERE email = %s", (email,))
        user = cursor.fetchone()
        if user and not user["is_verified"]:
            new_verify_token = secrets.token_hex(32)
            cursor.execute("UPDATE users SET verify_token = %s WHERE id = %s", (new_verify_token, user["id"]))
            connection.commit()
            cursor.close()
            connection.close()
            try:
                send_verification_email(email, new_verify_token)
                flash("Your email is not verified. A new verification link was sent.", "warning")
            except Exception:
                flash("Your email is not verified. Configure Gmail SMTP and try again.", "error")
            return render_template("login.html")

        cursor.close()
        connection.close()

        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            flash("Welcome back.", "success")
            return redirect(url_for("hello_world"))

        flash("Invalid email or password.", "error")
        return render_template("login.html")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


@app.route("/verify-email/<token>")
def verify_email(token):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    cursor.execute("SELECT id, username, is_verified FROM users WHERE verify_token = %s", (token,))
    user = cursor.fetchone()

    if not user:
        cursor.close()
        connection.close()
        flash("Invalid or expired verification link.", "error")
        return redirect(url_for("login"))

    cursor.execute("UPDATE users SET is_verified = %s, verify_token = NULL WHERE id = %s", (True, user["id"]))
    connection.commit()
    cursor.close()
    connection.close()

    session["user_id"] = user["id"]
    session["username"] = user["username"]
    flash("Email verified successfully.", "success")
    return redirect(url_for("hello_world"))


@app.route("/")
@login_required
def hello_world():
    user_id = session["user_id"]
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    cursor.execute("SELECT id, text, done FROM todos WHERE user_id = %s ORDER BY id DESC", (user_id,))
    todos = cursor.fetchall()
    cursor.close()
    connection.close()
    return render_template("index.html", todos=todos)


@app.route("/add", methods=["POST"])
@login_required
def add_todo():
    task = request.form.get("task", "").strip()
    if task:
        user_id = session["user_id"]
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute("INSERT INTO todos (user_id, text, done) VALUES (%s, %s, %s)", (user_id, task, False))
        connection.commit()
        cursor.close()
        connection.close()
    return redirect(url_for("hello_world"))


@app.route("/complete/<int:todo_id>")
@login_required
def complete_todo(todo_id):
    user_id = session["user_id"]
    connection = get_db_connection()
    cursor = connection.cursor()
    cursor.execute("UPDATE todos SET done = NOT done WHERE id = %s AND user_id = %s", (todo_id, user_id))
    connection.commit()
    cursor.close()
    connection.close()
    return redirect(url_for("hello_world"))


@app.route("/delete/<int:todo_id>")
@login_required
def delete_todo(todo_id):
    user_id = session["user_id"]
    connection = get_db_connection()
    cursor = connection.cursor()
    cursor.execute("DELETE FROM todos WHERE id = %s AND user_id = %s", (todo_id, user_id))
    connection.commit()
    cursor.close()
    connection.close()
    return redirect(url_for("hello_world"))


if __name__ == "__main__":
    initialize_database_once()
    app.run(
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "3000")),
        debug=os.getenv("FLASK_DEBUG", "1") == "1",
    )