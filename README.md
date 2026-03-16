# Flask Todo App with Authentication and Email Verification

A full-featured **Todo List Web Application** built with Flask.  
This app allows users to **sign up, verify their email, log in, and manage personal todo tasks**.

Each user has their own private todo list stored in a **MySQL database**.

---

# Introduction

This project is a **Flask-based Todo List Application** with user authentication and email verification.

The application allows users to:

- Create an account
- Verify their email using a Gmail verification link
- Log in securely
- Create, complete, and delete todo tasks
- Manage personal tasks associated with their account

All todos are stored in **MySQL** and linked to a specific user.

The application automatically **creates the database and tables on first run**, making it easy for other developers to set up.

---

# Technologies Used

## Backend
- Python
- Flask
- MySQL
- mysql-connector-python
- Werkzeug Security (password hashing)

## Email Service
- Gmail SMTP

## Frontend
- HTML
- Tailwind CSS
- JavaScript

## Other Python Modules
- smtplib
- email.message
- secrets
- functools
- os

---

# Features

- User signup
- Email verification via Gmail
- Secure password hashing
- User login/logout
- Protected routes using login decorator
- Personal todo list for each user
- Add tasks
- Mark tasks as complete
- Delete tasks
- Automatic database and table creation
- Environment variable configuration via `.env`

---

# Project Structure

```
project/
│
├── app.py
├── .env
├── requirements.txt
│
├── template/
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   └── signup.html
│
├── static/
│   ├── css/
│   └── js/
│
└── README.md
```

---

# Setup Process

## 1. Clone the Repository

```bash
git clone https://github.com/yourusername/flask-todo-app.git
cd flask-todo-app
```

---

## 2. Create Virtual Environment

```bash
python -m venv venv
```

Activate it:

### Windows

```bash
venv\Scripts\activate
```

### Linux / Mac

```bash
source venv/bin/activate
```

---

## 3. Install Dependencies

Create `requirements.txt`:

```
Flask
mysql-connector-python
Werkzeug
```

Install dependencies:

```bash
pip install -r requirements.txt
```

---

# Environment Configuration (.env)

Create a `.env` file in the project root.

Example configuration:

```
SECRET_KEY=your_secret_key

DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=flask_todo

MAIL_HOST=smtp.gmail.com
MAIL_PORT=587
MAIL_USER=your_gmail@gmail.com
MAIL_PASSWORD=your_app_password
MAIL_SENDER=your_gmail@gmail.com

APP_BASE_URL=http://localhost:3000
```

---

# Gmail Setup for Email Verification

Use **Google App Password**.

Steps:

1. Enable **2-Step Verification** in your Google account
2. Go to **Google App Passwords**
3. Generate a password for **Mail**
4. Use that password in the `.env` file

Example:

```
MAIL_PASSWORD=your_generated_app_password
```

---

# Running the Application

Start the Flask server:

```bash
python app.py
```

The server will run at:

```
http://localhost:3000
```

---

# Automatic Database Setup

The application automatically creates the required database and tables.

## Users Table

```
id
username
email
password_hash
is_verified
verify_token
created_at
```

## Todos Table

```
id
user_id
text
done
created_at
```

No manual SQL setup is required.

---

# Application Routes

## Authentication

```
/signup
/login
/logout
/verify-email/<token>
```

## Todo Operations

```
/            -> View todos
/add         -> Add task
/complete/id -> Toggle completion
/delete/id   -> Delete task
```

---

# Security Features

- Password hashing using `werkzeug.security`
- Session-based authentication
- Email verification before login
- SQL queries with parameterized inputs
- Environment variables for sensitive data

---

# Future Improvements

Possible improvements:

- Edit todo tasks
- Due dates and priorities
- Password reset via email
- User profile page
- REST API version
- Docker deployment
- PostgreSQL support
- JWT authentication
