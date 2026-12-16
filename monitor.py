import base64
import json
import os
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

# Configuration via environment variables
RPC_HOST = os.getenv("ZEBRA_RPC_HOST", "127.0.0.1")
RPC_PORT = os.getenv("ZEBRA_RPC_PORT", "8232")
RPC_URL = os.getenv("ZEBRA_RPC_URL", f"http://{RPC_HOST}:{RPC_PORT}")
DEFAULT_COOKIE_PATH = os.path.join(os.getenv("XDG_CACHE_HOME", os.path.expanduser("~/.cache")), "zebra", ".cookie"); COOKIE_PATH = os.path.expanduser(os.getenv("ZEBRA_COOKIE_PATH", "").strip()) or (DEFAULT_COOKIE_PATH if os.path.exists(DEFAULT_COOKIE_PATH) else "")
RPC_USER = os.getenv("ZEBRA_RPC_USER", "")
RPC_PASS = os.getenv("ZEBRA_RPC_PASS", "")
DISCORD_WEBHOOK = os.getenv("DISCORD_WEBHOOK_URL", "")

POLL_INTERVAL = int(os.getenv("POLL_INTERVAL_SECONDS", "10"))
MAX_STALL_SECONDS = int(os.getenv("MAX_STALL_SECONDS", "300"))  # ~4 mainnet blocks (75s each)
MIN_PEERS = int(os.getenv("MIN_PEERS", "4"))
ALERT_COOLDOWN = int(os.getenv("ALERT_COOLDOWN_SECONDS", "600"))


def get_auth_header() -> dict:
    """Supports Zebra's default .cookie auth or static user:pass."""
    creds = ""
    if COOKIE_PATH and os.path.exists(COOKIE_PATH):
        with open(COOKIE_PATH, "r", encoding="utf-8") as f:
            creds = f.read().strip()
    elif RPC_USER and RPC_PASS:
        creds = f"{RPC_USER}:{RPC_PASS}"

    if not creds:
        return {}
    token = base64.b64encode(creds.encode("utf-8")).decode("utf-8")
    return {"Authorization": f"Basic {token}"}


def rpc_call(method: str) -> dict:
    payload = json.dumps({
        "jsonrpc": "2.0",
        "id": "zebra-monitor",
        "method": method,
        "params": []
    }).encode("utf-8")

    headers = {"Content-Type": "application/json", **get_auth_header()}
    req = urllib.request.Request(RPC_URL, data=payload, headers=headers, method="POST")

    with urllib.request.urlopen(req, timeout=5) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        if data.get("error"):
            raise RuntimeError(f"RPC error: {data['error']}")
        return data["result"]


def send_alert(alert_type: str, message: str, last_alerts: dict) -> None:
    now = time.time()
    if now - last_alerts.get(alert_type, 0) < ALERT_COOLDOWN:
        return  # Suppress duplicate alerts during cooldown

    last_alerts[alert_type] = now
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    full_msg = f"Zebra Node Alert [{alert_type}]\n{message}\nTime: {timestamp}"
    print(f"[ALERT] {alert_type}: {message}")

    if not DISCORD_WEBHOOK:
        return

    body = json.dumps({"content": full_msg}).encode("utf-8")
    req = urllib.request.Request(
        DISCORD_WEBHOOK,
        data=body,
        headers={"Content-Type": "application/json", "User-Agent": "zebra-monitor/1.0"},
        method="POST",
    )
    try:
        urllib.request.urlopen(req, timeout=5)
    except urllib.error.URLError as e:
        print(f"[ERROR] Failed to send Discord webhook: {e}")


def main() -> None:
    print(f"Starting Zebra monitor -> {RPC_URL} (poll: {POLL_INTERVAL}s, stall: {MAX_STALL_SECONDS}s, min_peers: {MIN_PEERS})")
    last_height = None
    last_progress_time = time.time()
    last_alerts = {}

    while True:
        try:
            info = rpc_call("getinfo")
            height = info.get("blocks", 0)
            peers = info.get("connections", 0)
            errors = info.get("errors", "")
            build = info.get("build", "unknown")

            print(f"[OK] height={height} peers={peers} build={build}")

            # 1. Check block height progression
            if last_height is None or height > last_height:
                last_height = height
                last_progress_time = time.time()
            elif time.time() - last_progress_time >= MAX_STALL_SECONDS:
                stalled_for = int(time.time() - last_progress_time)
                send_alert("STALLED", f"Block height stuck at {height} for {stalled_for}s.", last_alerts)

            # 2. Check peer count
            if peers < MIN_PEERS:
                send_alert("LOW_PEERS", f"Peer count dropped to {peers} (minimum: {MIN_PEERS}).", last_alerts)

            # 3. Check node-reported errors
            if errors:
                send_alert("NODE_ERROR", f"Zebra reported error: {errors}", last_alerts)

        except Exception as e:
            send_alert("UNREACHABLE", f"Cannot reach Zebra RPC at {RPC_URL}: {e}", last_alerts)

        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    main()
