import json
import os
from datetime import datetime, timedelta

# ================================================
# DEVICE TRUST MANAGER
# Implements 4-layer device trust system:
# Layer 1 - Device + User binding
# Layer 2 - Trust expiry (30 days)
# Layer 3 - Location + Device must match
# Layer 4 - Failed attempts override trust
# ================================================

TRUST_FILE   = "logs/device_trust.json"
EXPIRY_DAYS  = 30

def load_trust():
    """Load trust data from file."""
    if not os.path.exists(TRUST_FILE):
        return {}
    try:
        with open(TRUST_FILE, "r") as f:
            return json.load(f)
    except:
        return {}

def save_trust(data):
    """Save trust data to file."""
    os.makedirs("logs", exist_ok=True)
    with open(TRUST_FILE, "w") as f:
        json.dump(data, f, indent=2)

# ── Layer 1 + 2: Device + User binding with expiry ──

def is_device_trusted(username, device_name):
    """
    Layer 1: Check if device is trusted for this specific user.
    Layer 2: Check if trust has not expired (30 days).
    """
    data = load_trust()
    user_devices = data.get(username, {})

    if device_name not in user_devices:
        return False  # Layer 1: device not trusted for this user

    # Layer 2: check expiry
    trust_date = datetime.strptime(user_devices[device_name]["trusted_since"], "%Y-%m-%d")
    expiry_date = trust_date + timedelta(days=EXPIRY_DAYS)

    if datetime.now() > expiry_date:
        print(f"  ⚠️  Device '{device_name}' trust expired for '{username}'")
        return False  # Layer 2: trust expired

    days_left = (expiry_date - datetime.now()).days
    print(f"  ✅ Device '{device_name}' trusted for '{username}' ({days_left} days remaining)")
    return True

def trust_device(username, device_name, location):
    """Save device as trusted for this user with current date and location."""
    data = load_trust()
    if username not in data:
        data[username] = {}

    data[username][device_name] = {
        "trusted_since": datetime.now().strftime("%Y-%m-%d"),
        "trusted_location": location,
        "expiry": (datetime.now() + timedelta(days=EXPIRY_DAYS)).strftime("%Y-%m-%d")
    }
    save_trust(data)
    print(f"  ✅ Device '{device_name}' trusted for '{username}' until {data[username][device_name]['expiry']}")

def get_trusted_location(username, device_name):
    """Get the location where device was originally trusted."""
    data = load_trust()
    user_devices = data.get(username, {})
    device_data = user_devices.get(device_name, {})
    return device_data.get("trusted_location", None)

# ── Layer 3: Location + Device match check ──────────

def is_location_matching(username, device_name, current_location):
    """
    Layer 3: Check if device is being used from its trusted location.
    Known device from new location = partial trust only.
    """
    trusted_location = get_trusted_location(username, device_name)
    if trusted_location is None:
        return False
    return trusted_location == current_location

# ── Main risk calculation with all 4 layers ─────────

def calculate_device_risk(username, device_name, current_location, failed_attempts):
    """
    Calculate risk considering all 4 layers.
    Returns (risk_addition, status_message)
    """
    device_trusted   = is_device_trusted(username, device_name)
    location_matches = is_location_matching(username, device_name, current_location)
    risk = 0
    messages = []

    if not device_trusted:
        # Layer 1/2: Unknown or expired device
        risk += 30
        messages.append("🔴 New/expired device +30")
    else:
        if not location_matches:
            # Layer 3: Known device but new location
            risk += 20
            messages.append("🟠 Known device, new location +20")
        else:
            messages.append("🟢 Known device, known location +0")

        # Layer 4: Failed attempts override trust
        if failed_attempts > 0:
            extra = min(failed_attempts * 15, 30)  # max +30 from this layer
            risk += extra
            messages.append(f"🔴 Failed attempts override +{extra}")

    return risk, messages, device_trusted