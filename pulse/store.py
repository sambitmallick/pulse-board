"""Demo data: the last 24 hours of health checks for each monitored service.

In a real deployment this comes from the checks database; the demo ships a
fixed history so the dashboard renders the same everywhere.
"""


def _history(pattern, base_latency):
    checks = []
    for hour, ok in enumerate(pattern):
        checks.append(
            {
                "t": f"2026-08-08T{hour:02d}:00:00Z",
                "ok": ok,
                "latency_ms": base_latency + (7 * hour) % 40,
            }
        )
    return checks


_UP = True
_DOWN = False

SERVICES = [
    {
        "name": "api-gateway",
        "history": _history([_UP] * 9 + [_DOWN, _DOWN] + [_UP] * 13, 38),
    },
    {
        "name": "worker-queue",
        "history": _history([_UP] * 24, 12),
    },
    {
        "name": "postgres-primary",
        "history": _history([_UP] * 20 + [_DOWN] + [_UP] * 3, 4),
    },
]
