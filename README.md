# Zebra Node Health Monitor (monitor.py)

A lightweight, zero-dependency Python 3 health monitor for Zcash zebrad nodes. Built using only the Python standard library so node operators can run it on Linux hosts or container environments without third-party dependencies.

## Features
- Zero dependencies: uses only Python 3 standard library modules.
- Polls zebrad JSON-RPC (getinfo) on a configurable interval.
- Supports Zebra .cookie authentication or basic user:pass authentication.
- Sends webhook alerts (such as Discord webhooks) with cooldown logic to avoid alert spam.
- Detects UNREACHABLE RPC, STALLED block height, LOW_PEERS, and NODE_ERROR conditions.
- Includes mock_zebrad.py for local testing in healthy, stalled, low_peers, and error modes.

## Live Verification
Tested live against a zebrad (v7.3.0) node on Rocky Linux with rootless Podman (--network=host), verifying LOW_PEERS alerting at 3 peers, NODE_ERROR detection, peer recovery up to 7 peers, and block height climbing past 11,200.

![Zebra Monitor Live Output](<Screenshot From 2026-12-14 18-17-23.png>)

## Quick Start

Run monitor.py against a zebrad RPC endpoint (Mainnet RPC port 8232 or Testnet RPC port 18232):

POLL_INTERVAL_SECONDS=10 \
MIN_PEERS=4 \
MAX_STALL_SECONDS=300 \
python3 monitor.py

## Environment Variables

- ZEBRA_RPC_HOST: Default host (loopback IPv4)
- ZEBRA_RPC_PORT: Default 8232
- ZEBRA_RPC_URL: Optional full RPC URL override
- ZEBRA_COOKIE_PATH: Optional path to Zebra .cookie file
- ZEBRA_RPC_USER: Optional basic auth username
- ZEBRA_RPC_PASS: Optional basic auth password
- DISCORD_WEBHOOK_URL: Optional Discord webhook URL for alert notifications
- POLL_INTERVAL_SECONDS: Default 10
- MAX_STALL_SECONDS: Default 300
- MIN_PEERS: Default 4
- ALERT_COOLDOWN_SECONDS: Default 600

## Local Testing with mock_zebrad.py

Start the mock server in one terminal (modes: healthy, stalled, low_peers, error):
python3 mock_zebrad.py stalled

Run the monitor in a second terminal:
POLL_INTERVAL_SECONDS=3 MAX_STALL_SECONDS=10 ALERT_COOLDOWN_SECONDS=30 python3 monitor.py

## License
MIT
