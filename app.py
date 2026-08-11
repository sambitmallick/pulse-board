"""pulse-board: a tiny status dashboard for the services we monitor."""

from itertools import batched

from flask import Flask, jsonify, render_template

from pulse.checks import (
    failures_in_window,
    total_downtime,
    uptime_percent,
    worst_latency,
)
from pulse.store import SERVICES

app = Flask(__name__)


def _service_view(svc):
    history = svc["history"]
    return {
        "name": svc["name"],
        "up": history[-1]["ok"],
        "uptime": uptime_percent(history),
        "recent_failures": len(failures_in_window(history)),
        "worst_latency": worst_latency(history),
        "downtime": total_downtime(history),
        "rows": [list(row) for row in batched(history, 12)],
    }


@app.route("/")
def dashboard():
    return render_template("index.html", services=[_service_view(s) for s in SERVICES])


@app.route("/api/status")
def api_status():
    return jsonify(
        {
            s["name"]: {
                "up": s["history"][-1]["ok"],
                "uptime": uptime_percent(s["history"]),
            }
            for s in SERVICES
        }
    )


if __name__ == "__main__":
    app.run(debug=True)
