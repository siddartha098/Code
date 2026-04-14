import secrets
import time
from secret_sharing.shamir import generate_shares, reconstruct_secret
from auth.original_auth import PKG, Hub, Device

PRIME = 208351617316091241234326746312124448251235562226470491514186331217050270460481


def threshold_auth(device_names, threshold):
    num_devices = len(device_names)

    print(f"\n🔐 Threshold Authentication")
    print(f"   Total registered devices : 10")
    print(f"   Devices selected         : {num_devices}")
    print(f"   Threshold needed         : {threshold}")
    print("=" * 55)

    pkg    = PKG()
    hub    = Hub("HUB_MAIN", pkg)
    secret = secrets.randbits(256) % PRIME
    shares = generate_shares(secret, num_devices, threshold, prime=PRIME)
    print(f"🔑 Secret split into {num_devices} shares (need {threshold})\n")

    collected_shares  = []
    device_metrics    = []
    total_start       = time.time()

    for i, device_id in enumerate(device_names):
        device = Device(device_id, pkg)
        try:
            success, metrics = device.authenticate_with_hub(hub)
            device_metrics.append(metrics)

            status = "✅" if success else "❌"
            print(f"  {status} {device_id:25} | "
                  f"P1={'✔' if metrics['phase1_passed'] else '✘'} "
                  f"P2={'✔' if metrics['phase2_passed'] else '✘'} "
                  f"SK={'✔' if metrics['session_key_ok'] else '✘'} | "
                  f"{metrics['auth_time_ms']} ms")

            if success:
                collected_shares.append(shares[i])
        except Exception as e:
            print(f"  ⚠️  {device_id} error: {e}")
            device_metrics.append({
                "device_id": device_id,
                "phase1_passed": False,
                "phase2_passed": False,
                "session_key_ok": False,
                "auth_time_ms": 0,
                "success": False,
            })
            continue

        if len(collected_shares) >= threshold:
            print(f"\n  ✔ Threshold of {threshold} reached — stopping early")
            break

    total_time = round((time.time() - total_start) * 1000, 2)

    # ── Summary metrics ──────────────────────────────────
    passed       = [m for m in device_metrics if m["success"]]
    failed       = [m for m in device_metrics if not m["success"]]
    auth_times   = [m["auth_time_ms"] for m in device_metrics if m["auth_time_ms"] > 0]
    avg_time     = round(sum(auth_times) / len(auth_times), 2) if auth_times else 0
    fastest      = min(auth_times) if auth_times else 0
    slowest      = max(auth_times) if auth_times else 0

    print(f"\n{'─'*55}")
    print(f"  📊 Authentication Summary")
    print(f"{'─'*55}")
    print(f"  Devices selected       : {num_devices}")
    print(f"  Devices attempted      : {len(device_metrics)}")
    print(f"  Devices passed         : {len(passed)}")
    print(f"  Devices failed         : {len(failed)}")
    print(f"  Threshold required     : {threshold}")
    print(f"  Shares collected       : {len(collected_shares)}")
    print(f"  Avg auth time          : {avg_time} ms")
    print(f"  Fastest device         : {fastest} ms")
    print(f"  Slowest device         : {slowest} ms")
    print(f"  Total auth time        : {total_time} ms")
    print(f"{'─'*55}")

    if len(collected_shares) < threshold:
        print("❌ THRESHOLD AUTH FAILED — not enough devices")
        return False, {}

    # Shamir reconstruction
    shamir_start    = time.time()
    recovered       = reconstruct_secret(collected_shares, prime=PRIME)
    shamir_time     = round((time.time() - shamir_start) * 1000, 2)

    success = (recovered == secret)

    metrics_summary = {
        "devices_selected":     num_devices,
        "devices_attempted":    len(device_metrics),
        "devices_passed":       len(passed),
        "devices_failed":       len(failed),
        "threshold":            threshold,
        "shares_collected":     len(collected_shares),
        "avg_auth_time_ms":     avg_time,
        "fastest_device_ms":    fastest,
        "slowest_device_ms":    slowest,
        "total_auth_time_ms":   total_time,
        "shamir_time_ms":       shamir_time,
        "device_results":       device_metrics,
    }

    if success:
        print(f"  ⏱  Shamir reconstruction  : {shamir_time} ms")
        print(f"\n🎯 THRESHOLD AUTH SUCCESS ✅")
    else:
        print("❌ THRESHOLD AUTH FAILED — secret mismatch")

    return success, metrics_summary