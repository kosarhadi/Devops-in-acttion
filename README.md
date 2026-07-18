# 🛡️ Flask DoS/DDoS Protection

A lightweight visitor-tracking and rate-limiting middleware for Flask, backed by Redis. It counts requests per IP, ranks the most active visitors, and automatically blocks any IP that crosses a request threshold.

## Table of Contents

- [Project Structure](#project-structure)
- [Features](#features)
- [How It Works](#how-it-works)
- [Requirements](#requirements)
- [Installation](#installation-ubuntu)
- [Usage](#usage)
- [Running with Docker](#running-with-docker)
- [API Endpoints](#api-endpoints)
- [Configuration](#configuration)
- [Known Limitations](#known-limitations)

## Project Structure

```
dos-protection/
├── Dos-Protection/
│   ├── myproject.py
│   ├── requirements.txt
│   └── Dockerfile
├── .gitignore
├── .dockerignore
├── docker-compose.yml
└── README.md
```

## Features

-  **Global visit counter** — tracks total requests across the app
-  **Per-IP visit tracking** — counts requests from each unique IP
-  **Top visitors ranking** — sorted set of the most active IPs
-  **Basic rate limiting** — blocks (HTTP 403) any IP after 100 requests

## How It Works

Every incoming request runs through a `before_request` hook that:

1. Increments a global `total_visits` counter in Redis
2. Increments a per-IP hash counter (`ip_visits`)
3. Updates a sorted set (`top_visitors`) used to rank IPs by activity
4. Increments a per-IP rate-limit counter (`rate:{ip}`) — once it exceeds 100, the request is rejected with a 403

Redis is used because these operations need to be fast and atomic, and shouldn't add noticeable latency to every request.

## Requirements

- Python 3.8+
- Redis server running locally (or reachable over the network)
- Python packages: `flask`, `redis` (see `requirements.txt`)

## Installation (Ubuntu)

```bash
# Install and start Redis
sudo apt update
sudo apt install redis-server -y
sudo systemctl enable --now redis-server

# Clone the repo
git clone https://github.com/<your-username>/<your-repo>.git
cd <your-repo>

# Install Python dependencies
pip install -r Dos-Protection/requirements.txt
```

## Usage

```bash
cd Dos-Protection
python3 myproject.py
```

The app runs on `0.0.0.0:5000` by default.

## Running with Docker

The project ships with a `Dockerfile` and `docker-compose.yml` that run the Flask app and Redis together — no manual Redis install needed.

```bash
docker compose up --build
```

This starts:
- **`app`** — the Flask app, exposed on `http://localhost:5000`
- **`redis`** — a Redis 7 container the app connects to automatically via the `REDIS_HOST=redis` environment variable

To stop everything:
```bash
docker compose down
```

To stop and also wipe the stored Redis data:
```bash
docker compose down -v
```

## API Endpoints

| Endpoint    | Method | Description                                        |
|-------------|--------|-----------------------------------------------------|
| `/`         | GET    | Returns the caller's IP and their visit count        |
| `/status`   | GET    | Returns the total number of visits to the app         |
| `/maximum`  | GET    | Returns the IP with the most visits and its count      |

### Example requests

```bash
curl http://localhost:5000/
# {"ip": "127.0.0.1", "your_visits": 1}

curl http://localhost:5000/status
# {"total_visits": 5}

curl http://localhost:5000/maximum
# {"ip": "127.0.0.1", "visits": 5}
```

## Configuration

Redis connection settings are set in `Dos-Protection/myproject.py`:

```python
r = redis.Redis(
    host="localhost",
    port=6379,
    decode_responses=True
)
```

Change `host` / `port` if Redis is running elsewhere. The rate-limit threshold (currently `100` requests) is set inline in `track_visitor()` and can be adjusted there.

## Known Limitations

- **Rate limit never resets.** The `rate:{ip}` counter has no expiry (TTL), so once an IP crosses 100 requests it stays blocked forever, rather than being limited per time window (e.g. 100 requests/minute). To add a rolling window:
  ```python
  requests = r.incr(key)
  if requests == 1:
      r.expire(key, 60)  # reset every 60 seconds
  ```
- **Trusts `request.remote_addr` directly**, which can be spoofed, or — if you're behind a reverse proxy (nginx, Cloudflare, etc.) — may just show the proxy's IP for every visitor. If deployed behind a proxy, use `ProxyFix` from `werkzeug.middleware.proxy_fix` and read the `X-Forwarded-For` header correctly.
- **No persistence guarantees** beyond Redis's own persistence settings — counters reset if Redis data is lost.
- This is **application-layer rate limiting**, not true DDoS protection. It won't help against high-volume network/transport-layer floods; for that you'd want protection further upstream (firewall rules, a CDN/WAF like Cloudflare, `fail2ban`, or `iptables`/`nftables` rate limiting)
