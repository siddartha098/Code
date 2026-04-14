def calculate_risk(user_data):
    risk = 0

    # Failed attempts (each attempt adds 10 points)
    risk += user_data.get("failed_attempts", 0) * 10

    # Device risk (from device_trust 4-layer system)
    risk += user_data.get("device_risk", 0)

    # Midnight login
    if user_data.get("is_midnight", False):
        risk += 20

    # New location (only if device trust didn't already handle it)
    if user_data.get("new_location", False) and user_data.get("device_risk", 0) == 0:
        risk += 30

    return risk

def get_threshold(risk):
    if risk < 20:
        return 3
    elif risk < 50:
        return 4
    else:
        return 5