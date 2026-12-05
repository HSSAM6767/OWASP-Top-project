# OWASP Top 10 – Secure Task Manager

A small Flask task manager for learning five web security improvements.

## Features
- Register and log in
- Create and view your own tasks
- Search users by username

## Five security fixes
1. Broken Access Control: checks that a task belongs to the logged-in user.
2. Security Misconfiguration: disables debug mode and avoids exposing detailed errors.
3. Cryptographic Failures: hashes passwords before storing them.
4. Injection: uses parameterized SQL queries.
5. Authentication Failures: limits repeated login attempts and configures safer session cookies.

## Run locally
Install Python, then run:
```bash
pip install -r requirements.txt
# Set APP_SECRET_KEY to a long random value before deployment.
python app.py
```
Run the tests with `pytest`.

This is a learning example. Run and verify it locally before claiming that the tests pass. Use HTTPS and set SESSION_COOKIE_SECURE=True in a real deployment.
