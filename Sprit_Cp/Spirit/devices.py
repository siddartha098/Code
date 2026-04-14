import random

# ================================================
# DEVICE REGISTRY
# All 10 registered devices in the system.
# ================================================

REGISTERED_DEVICES = [
    "Sidda_Laptop",
    "Sidda_Phone",
    "Sidda_Tablet",
    "Sidda_SmartWatch",
    "Sidda_HomePC",
    "Sidda_WorkPC",
    "Sidda_iPad",
    "Sidda_TV",
    "Sidda_Router",
    "Sidda_RaspberryPi",
]

TOTAL_DEVICES = len(REGISTERED_DEVICES)

def get_devices_for_risk(action):
    """
    Randomly selects devices from the pool based on risk decision.

    ALLOW  → 3  random devices, need 2
    MEDIUM → 6  random devices, need 4
    HIGH   → 10 random devices, need 8
    BLOCK  → blocked
    """
    if action == "ALLOW":
        selected  = random.sample(REGISTERED_DEVICES, 3)
        threshold = 2

    elif action == "MEDIUM":
        selected  = random.sample(REGISTERED_DEVICES, 6)
        threshold = 4

    elif action == "HIGH":
        selected  = random.sample(REGISTERED_DEVICES, 10)
        threshold = 8

    else:  # BLOCK
        selected  = []
        threshold = 0

    return selected, threshold