import random
import time
from Components.EC import EC
from Components.TatePairing import TatePairing


def bilinear_map(P, Q, ec):
    return TatePairing.computeF(TatePairing, P, Q, ec)


def registry_rnd(identity, gamma, ec):
    Q  = ec.at(identity)
    gQ = ec.mulJ(Q, gamma)
    return Q, gQ


class PKG:
    def __init__(self):
        self.ec = EC()
        self.gamma = random.getrandbits(256)

    def register(self, identity):
        Q, gQ = registry_rnd(identity, self.gamma, self.ec)
        return Q, gQ


class Device:
    def __init__(self, device_id, pkg):
        self.device_id = device_id
        self.ec = pkg.ec
        self.Q, self.gQ = pkg.register(device_id)

    def authenticate_with_hub(self, hub):
        metrics = {
            "device_id":        self.device_id,
            "phase1_passed":    False,
            "phase2_passed":    False,
            "session_key_ok":   False,
            "auth_time_ms":     0,
            "success":          False,
        }

        start = time.time()

        # Phase 1 — Device proves to Hub
        A1       = bilinear_map(self.gQ, hub.Q,  self.ec)
        A1_check = bilinear_map(self.Q,  hub.gQ, self.ec)
        if A1.real != A1_check.real:
            metrics["auth_time_ms"] = round((time.time() - start) * 1000, 2)
            return False, metrics
        metrics["phase1_passed"] = True

        # Phase 2 — Hub proves to Device
        A2       = bilinear_map(hub.gQ, self.Q,  self.ec)
        A2_check = bilinear_map(hub.Q,  self.gQ, self.ec)
        if A2.real != A2_check.real:
            metrics["auth_time_ms"] = round((time.time() - start) * 1000, 2)
            return False, metrics
        metrics["phase2_passed"] = True

        # Phase 3 — Session key
        SK_device = bilinear_map(self.gQ, hub.gQ, self.ec)
        SK_hub    = bilinear_map(hub.gQ,  self.gQ, self.ec)
        if SK_device.real != SK_hub.real:
            metrics["auth_time_ms"] = round((time.time() - start) * 1000, 2)
            return False, metrics
        metrics["session_key_ok"] = True

        metrics["auth_time_ms"] = round((time.time() - start) * 1000, 2)
        metrics["success"]      = True
        return True, metrics


class Hub:
    def __init__(self, hub_id, pkg):
        self.hub_id = hub_id
        self.ec     = pkg.ec
        self.Q, self.gQ = pkg.register(hub_id)


def run_original_auth(device_id=None):
    if device_id is None:
        device_id = "DEVICE_" + str(int(time.time() * 1000) % 10000)
    pkg    = PKG()
    hub    = Hub("HUB_MAIN", pkg)
    device = Device(device_id, pkg)
    success, metrics = device.authenticate_with_hub(hub)
    return success