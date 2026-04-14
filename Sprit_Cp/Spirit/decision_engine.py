def decide_action(risk):
    if risk < 20:
        return "ALLOW"
    elif risk < 50:
        return "MEDIUM"
    elif risk < 80:
        return "HIGH"
    else:
        return "BLOCK"
