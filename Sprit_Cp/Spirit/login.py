import bcrypt
import json
import os
from datetime import datetime, timedelta

# ================================================
# PASSWORD REGISTRY
# Passwords stored as bcrypt hashes.
# ================================================

REGISTERED_USERS = {
    "sidda": bcrypt.hashpw(b"sidda@123", bcrypt.gensalt()).decode(),
    "admin": bcrypt.hashpw(b"admin@456", bcrypt.gensalt()).decode(),
}

ATTEMPTS_FILE  = "logs/failed_attempts.json"
LOCKOUT_MINS   = 15
MAX_ATTEMPTS   = 3

# ── Load / Save ────────────────────────────────

def load_data():
    if not os.path.exists(ATTEMPTS_FILE):
        return {}
    try:
        with open(ATTEMPTS_FILE, "r") as f:
            data = json.load(f)
        # Fix old format: convert int values to dict
        for key in data:
            if isinstance(data[key], int):
                data[key] = {"failed_attempts": data[key], "locked_until": None}
        return data
    except:
        return {}

def save_data(data):
    os.makedirs("logs", exist_ok=True)
    with open(ATTEMPTS_FILE, "w") as f:
        json.dump(data, f, indent=2)

# ── Lockout check ──────────────────────────────

def is_locked_out(username):
    """
    Check if account is currently locked out.
    Returns (locked, minutes_remaining)
    """
    data = load_data()
    user = data.get(username, {})
    locked_until = user.get("locked_until", None)

    if locked_until is None:
        return False, 0

    locked_until_dt = datetime.strptime(locked_until, "%Y-%m-%d %H:%M:%S")

    if datetime.now() < locked_until_dt:
        mins_left = round((locked_until_dt - datetime.now()).seconds / 60, 1)
        return True, mins_left

    # Lockout expired — reset
    user["locked_until"]    = None
    user["failed_attempts"] = 0
    data[username] = user
    save_data(data)
    return False, 0

def lock_account(username):
    """Lock account for LOCKOUT_MINS minutes."""
    data = load_data()
    if username not in data:
        data[username] = {}

    locked_until = datetime.now() + timedelta(minutes=LOCKOUT_MINS)
    data[username]["locked_until"] = locked_until.strftime("%Y-%m-%d %H:%M:%S")
    save_data(data)
    print(f"  🔒 Account '{username}' locked until {data[username]['locked_until']}")

# ── Failed attempts tracking ───────────────────

def get_failed_attempts(username):
    data = load_data()
    return data.get(username, {}).get("failed_attempts", 0)

def increment_failed_attempts(username):
    data = load_data()
    if username not in data:
        data[username] = {}

    data[username]["failed_attempts"] = data[username].get("failed_attempts", 0) + 1
    count = data[username]["failed_attempts"]
    save_data(data)
    print(f"  ⚠️  Failed attempt #{count} recorded for '{username}'")

    # Lock account if max attempts reached
    if count >= MAX_ATTEMPTS:
        lock_account(username)

    return count

def reset_failed_attempts(username):
    data = load_data()
    if username not in data:
        data[username] = {}
    data[username]["failed_attempts"] = 0
    data[username]["locked_until"]    = None
    save_data(data)

# ── Password verification ──────────────────────

def verify_password(username, password):
    """
    Verify credentials using bcrypt.
    Returns (success, failed_attempts)
    """
    # Check lockout FIRST
    locked, mins_left = is_locked_out(username)
    if locked:
        print(f"  🔒 Account locked — try again in {mins_left} minutes")
        return False, get_failed_attempts(username)

    stored_hash = REGISTERED_USERS.get(username)

    # Unknown username
    if stored_hash is None:
        bcrypt.checkpw(b"dummy", bcrypt.hashpw(b"dummy", bcrypt.gensalt()))
        count = increment_failed_attempts(username)
        return False, count

    # bcrypt constant-time comparison
    if bcrypt.checkpw(password.encode(), stored_hash.encode()):
        attempts = get_failed_attempts(username)
        reset_failed_attempts(username)
        return True, attempts
    else:
        count = increment_failed_attempts(username)
        return False, count