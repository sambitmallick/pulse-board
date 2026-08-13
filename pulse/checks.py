"""Health-check math for the pulse-board dashboard."""


def uptime_percent(history):
    """Percentage of checks in `history` that passed."""
    if not history:
        return 0.0
    passed = sum(1 for check in history if check["ok"])
    return round(100 * passed / len(history), 1)


def failures_in_window(history, window=5):
    """Failed checks among the most recent `window` checks."""
    recent = history[-window:]
    return [check for check in recent if not check["ok"]]


def worst_latency(history, window=5):
    """Highest latency seen in the recent window, in milliseconds."""
    recent = history[-window:]
    latencies = sorted(check["latency_ms"] for check in recent)
    return latencies[-1] if latencies else 0


def flap_count(history):
    """How many times the service flipped between up and down in this window."""
    flips = 0
    for i in range(len(history)):
        if history[i]["ok"] != history[i - 1]["ok"]:
            flips += 1
    return flips


def is_flapping(history):
    """A service is flapping if it changed state too many times recently."""
    return flap_count(history) > 3
