
from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import os
import datetime

SECRET_KEY = "HACKATHON-2026-SECURE"
LOOKAHEAD_WINDOW = 3

state = {
    "balance": 250000000,
    "serverCounter": 1,
    "trustedDevices": [],
    "history": [
        {"dest": "Transfer ke BCA - 552019283", "amount": 15000000, "time": "Hari ini, 09:15 WIB"}
    ]
}

def get_real_mac(ip):
    try:
        with open("/proc/net/arp", "r") as f:
            for line in f.readlines()[1:]:
                parts = line.split()
                if len(parts) >= 4 and parts[0] == ip and parts[3] != "00:00:00:00:00:00":
                    return parts[3].upper()
    except Exception:
        pass
    # Fallback jika diakses dari localhost board itu sendiri
    return "LOCAL-" + ip

def fnv1a_hash(data):
    h = 2166136261
    for b in data.encode("utf-8"):
        h ^= b
        h = (h * 16777619) & 0xFFFFFFFF
    return h

def compute_otp(counter):
    payload = f"{SECRET_KEY}:{counter}"
    return str(fnv1a_hash(payload) % 1000000).zfill(6)

def verify_otp(input_otp):
    for i in range(LOOKAHEAD_WINDOW + 1):
        test_c = state["serverCounter"] + i
        if input_otp == compute_otp(test_c):
            state["serverCounter"] = test_c + 1
            return True
    return False

class Handler(BaseHTTPRequestHandler):
    def send_json(self, code, data):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode("utf-8"))

    def do_GET(self):
        client_ip = self.client_address[0]
        mac = get_real_mac(client_ip)

        # Otomatis daftarkan perangkat pertama yang membuka web sebagai Admin Utama
        if len(state["trustedDevices"]) == 0:
            state["trustedDevices"].append({"name": "Perangkat Utama (Auto)", "mac": mac})

        if self.path == "/" or self.path == "/index.html":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            with open("index.html", "rb") as f:
                self.wfile.write(f.read())
        elif self.path == "/api/me":
            is_trusted = any(d["mac"].upper() == mac.upper() for d in state["trustedDevices"])
            self.send_json(200, {
                "ip": client_ip,
                "mac": mac,
                "isTrusted": is_trusted,
                "balance": state["balance"],
                "serverCounter": state["serverCounter"],
                "trustedDevices": state["trustedDevices"],
                "history": state["history"]
            })
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        client_ip = self.client_address[0]
        mac = get_real_mac(client_ip)
        action = body.get("action")

        if action == "RESET":
            state["balance"] = 250000000
            state["serverCounter"] = 1
            state["trustedDevices"] = [{"name": "Perangkat Utama", "mac": mac}]
            state["history"] = [{"dest": "Transfer ke BCA - 552019283", "amount": 15000000, "time": "Hari ini, 09:15 WIB"}]
            return self.send_json(200, {"ok": True, "msg": "Demo & Counter berhasil di-reset ke #1."})

        otp = str(body.get("otp", "")).strip()
        if not verify_otp(otp):
            return self.send_json(403, {"ok": False, "msg": "❌ Ditolak! OTP Salah atau Sudah Digunakan (Anti-Replay)."})

        if action == "TRANSFER":
            is_trusted = any(d["mac"].upper() == mac.upper() for d in state["trustedDevices"])
            if not is_trusted:
                return self.send_json(403, {"ok": False, "msg": "⛔ MAC Address tidak terdaftar di Whitelist!"})
            amount = int(body.get("amount", 0))
            dest = body.get("dest", "")
            if amount <= 0 or amount > state["balance"]:
                return self.send_json(400, {"ok": False, "msg": "Nominal tidak valid atau saldo kurang."})
            state["balance"] -= amount
            now = datetime.datetime.now().strftime("%H:%M WIB")
            state["history"].insert(0, {"dest": dest, "amount": amount, "time": f"Baru saja, {now}"})
            return self.send_json(200, {"ok": True, "msg": "✅ Transfer Berhasil Diotorisasi!"})

        elif action == "ADD":
            name = body.get("name", "Perangkat Baru").strip()
            new_mac = body.get("mac", "").strip().upper()
            if not any(d["mac"].upper() == new_mac for d in state["trustedDevices"]):
                state["trustedDevices"].append({"name": name, "mac": new_mac})
            return self.send_json(200, {"ok": True, "msg": "✅ Perangkat Berhasil Ditambahkan!"})

        elif action == "REVOKE":
            target_mac = body.get("mac", "").strip().upper()
            state["trustedDevices"] = [d for d in state["trustedDevices"] if d["mac"].upper() != target_mac]
            return self.send_json(200, {"ok": True, "msg": "✅ Akses Perangkat Berhasil Dicabut!"})

        self.send_json(400, {"ok": False, "msg": "Aksi tidak dikenal."})

print("🚀 UnoKey Bank Server berjalan di http://0.0.0.0:8000")
HTTPServer(("0.0.0.0", 8000), Handler).serve_forever()