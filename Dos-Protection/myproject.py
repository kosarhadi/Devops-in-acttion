import os
from flask import Flask, request, abort
import redis

app = Flask(__name__)

r = redis.Redis(
    host=os.environ.get("REDIS_HOST", "localhost"),
    port=int(os.environ.get("REDIS_PORT", 6379)),
    decode_responses=True
)


@app.before_request
def track_visitor():
    ip = request.remote_addr
    # Total visits
    r.incr("total_visits")
    # Per-IP visits
    r.hincrby(
        "ip_visits",
        ip,
        1
    )
    # Ranking
    r.zincrby(
        "top_visitors",
        1,
        ip
    )
    # Rate limiting
    key = f"rate:{ip}"
    requests = r.incr(key)
    if requests > 100:
        abort(403)


@app.route("/")
def show_ip():
    ip = request.remote_addr
    visits = r.hget(
        "ip_visits",
        ip
    )
    return {
        "ip": ip,
        "your_visits": int(visits)
    }


@app.route("/status")
def status():
    total = r.get("total_visits")
    return {
        "total_visits": int(total or 0)
    }


@app.route("/maximum")
def maximum():
    top = r.zrevrange(
        "top_visitors",
        0,
        0,
        withscores=True
    )
    if not top:
        return {
            "message": "No visits"
        }
    ip, count = top[0]
    return {
        "ip": ip,
        "visits": int(count)
    }


if __name__ == "__main__":
    app.run(host="0.0.0.0")
