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


def peak_latency(history):
    """The highest latency ever seen, across the whole history."""
    history.sort(key=lambda check: check["latency_ms"])
    return history[-1]["latency_ms"] if history else 0
