from datetime import datetime
import platform
import time
import requests

from auth.original_auth import run_original_auth, PKG, Hub, Device
from auth.threshold_auth import threshold_auth
from risk_engine.risk import calculate_risk
from decision_engine import decide_action
from blockchain.blockchain import Blockchain
from devices import REGISTERED_DEVICES, TOTAL_DEVICES, get_devices_for_risk
from login import verify_password, get_failed_attempts
from device_trust import calculate_device_risk, trust_device, is_device_trusted

blockchain = Blockchain()

# ── 1. PASSWORD LOGIN ──────────────────────────────────
print("\n" + "=" * 55)
print("     🔐 SPIRIT_CP — SECURE LOGIN")
print("=" * 55)

MAX_LOGIN_TRIES = 3
login_success   = False
session_failed  = 0
username        = ""

for attempt in range(1, MAX_LOGIN_TRIES + 1):
    print(f"\nAttempt {attempt}/{MAX_LOGIN_TRIES}")
    username = input("  Username : ")
    password = input("  Password : ")

    success, user_failed = verify_password(username, password)

    if success:
        print(f"  ✅ Credentials verified!")
        failed_attempts = max(session_failed, user_failed)
        login_success   = True
        break
    else:
        session_failed += 1
        remaining = MAX_LOGIN_TRIES - attempt
        print(f"  ❌ Wrong credentials — session failed attempts: {session_failed}")
        if remaining > 0:
            print(f"  {remaining} attempt(s) remaining")

if not login_success:
    print("\n🚫 Too many failed attempts — access denied")
    exit()

# ── 2. Time ────────────────────────────────────────────
current_time = datetime.now()
is_midnight  = current_time.hour < 6

# ── 3. Device ──────────────────────────────────────────
device_name = platform.node()

# ── 4. Location ────────────────────────────────────────
def get_location():
    try:
        response = requests.get("https://ipinfo.io/json", timeout=5)
        data = response.json()
        return data.get("city", "Unknown")
    except Exception:
        return "Unknown"

current_location = get_location()

# ── 5. 4-Layer device trust check ──────────────────────
print(f"\n🔍 Device Trust Check")
print(f"{'─'*55}")
device_risk, trust_messages, device_trusted = calculate_device_risk(
    username, device_name, current_location, failed_attempts
)
for msg in trust_messages:
    print(f"  {msg}")

new_location = current_location not in ["Chennai", "Vijayawada"]

# ── 6. Build user data ─────────────────────────────────
user_data = {
    "failed_attempts": failed_attempts,
    "device_risk":     device_risk,
    "is_midnight":     is_midnight,
    "new_location":    new_location,
}

# ── 7. Risk score ──────────────────────────────────────
risk   = calculate_risk(user_data)
action = decide_action(risk)
selected_devices, threshold = get_devices_for_risk(action)

# ── 8. Print metrics ───────────────────────────────────
print(f"\n" + "=" * 55)
print(f"     🧠 RISK-BASED AUTHENTICATION SYSTEM")
print(f"=" * 55)

print(f"\n📋 CONTEXT METRICS")
print(f"{'─'*55}")
print(f"  📍 Location        : {current_location} ({'🔴 new' if new_location else '🟢 known'})")
print(f"  💻 Device          : {device_name} ({'🔴 new' if not device_trusted else '🟢 trusted'})")
print(f"  ⏰ Time            : {current_time.strftime('%Y-%m-%d %H:%M:%S')} ({'🔴 midnight' if is_midnight else '🟢 normal'})")
print(f"  🔑 Failed attempts : {failed_attempts}")

print(f"\n📊 RISK METRICS")
print(f"{'─'*55}")
print(f"  Failed attempts  : {failed_attempts} × 10  = {failed_attempts * 10} pts")
print(f"  Device risk      : 4-layer check   = {device_risk} pts")
print(f"  Midnight login   : {'Yes' if is_midnight  else 'No'}           = {20 if is_midnight  else 0} pts")
print(f"  New location     : {'Yes' if new_location else 'No'}           = {30 if new_location and device_risk == 0 else 0} pts")
print(f"  {'─'*30}")
print(f"  🎯 Total Risk Score : {risk}")
print(f"  ⚙️  Decision        : {action}")

print(f"\n📱 DEVICE METRICS")
print(f"{'─'*55}")
print(f"  Total registered  : {TOTAL_DEVICES}")
print(f"  Selected          : {len(selected_devices)}")
print(f"  Threshold needed  : {threshold}")
if selected_devices:
    for i, d in enumerate(selected_devices, 1):
        print(f"  {i:2}. {d}")

# ── 9. Auth flow ───────────────────────────────────────
print(f"\n🔒 AUTHENTICATION")
print(f"{'─'*55}")

auth_start   = time.time()
auth_metrics = {}

if action == "ALLOW":
    pkg    = PKG()
    hub    = Hub("HUB_MAIN", pkg)
    device = Device(selected_devices[0], pkg)
    success, device_m = device.authenticate_with_hub(hub)
    result = success
    auth_metrics = {
        "devices_passed":     1 if success else 0,
        "devices_failed":     0 if success else 1,
        "avg_auth_time_ms":   device_m.get("auth_time_ms", 0),
        "fastest_device_ms":  device_m.get("auth_time_ms", 0),
        "slowest_device_ms":  device_m.get("auth_time_ms", 0),
        "shamir_time_ms":     0,
        "total_auth_time_ms": device_m.get("auth_time_ms", 0),
    }

elif action in ("MEDIUM", "HIGH"):
    result, auth_metrics = threshold_auth(selected_devices, threshold)

else:
    print("🚫 ACCESS BLOCKED — risk score too high")
    result = False

total_auth_time = round((time.time() - auth_start) * 1000, 2)

# ── 10. Learn device trust on success ─────────────────
if result and not device_trusted:
    trust_device(username, device_name, current_location)
    print(f"\n✅ Device \'{device_name}\' trusted for \'{username}\' (30 days)")

# ── 11. Final metrics summary ──────────────────────────
print(f"\n{'='*55}")
print(f"  📈 FINAL METRICS SUMMARY")
print(f"{'='*55}")
print(f"  User                : {username}")
print(f"  Risk Score          : {risk}")
print(f"  Decision            : {action}")
print(f"  Device Trust        : {'✅ Trusted' if device_trusted else '🔴 New/Expired'}")
print(f"  Failed Attempts     : {failed_attempts}")
print(f"  Devices Selected    : {len(selected_devices)}/{TOTAL_DEVICES}")
print(f"  Threshold           : {threshold}")
if auth_metrics:
    print(f"  Devices Passed      : {auth_metrics.get('devices_passed', '-')}")
    print(f"  Devices Failed      : {auth_metrics.get('devices_failed', '-')}")
    print(f"  Avg Auth Time       : {auth_metrics.get('avg_auth_time_ms', '-')} ms")
    print(f"  Fastest Device      : {auth_metrics.get('fastest_device_ms', '-')} ms")
    print(f"  Slowest Device      : {auth_metrics.get('slowest_device_ms', '-')} ms")
    print(f"  Shamir Recon Time   : {auth_metrics.get('shamir_time_ms', '-')} ms")
print(f"  Total Auth Time     : {total_auth_time} ms")
print(f"  Final Result        : {'✅ SUCCESS' if result else '❌ FAILED'}")
print(f"{'='*55}")

# ── 12. Blockchain log ─────────────────────────────────
blockchain.add_block({
    "timestamp":          str(current_time),
    "username":           username,
    "location":           current_location,
    "device":             device_name,
    "device_trusted":     device_trusted,
    "device_risk":        device_risk,
    "is_midnight":        is_midnight,
    "failed_attempts":    failed_attempts,
    "new_location":       new_location,
    "risk_score":         risk,
    "decision":           action,
    "devices_selected":   selected_devices,
    "threshold":          threshold,
    "devices_passed":     auth_metrics.get("devices_passed", 0),
    "avg_auth_time_ms":   auth_metrics.get("avg_auth_time_ms", 0),
    "total_auth_time_ms": total_auth_time,
    "result":             result,
})

blockchain.save_to_file()
print(f"\n🔗 Blockchain valid : {blockchain.is_valid()}")
print(f"📝 Log saved        : logs/blockchain_log.txt")