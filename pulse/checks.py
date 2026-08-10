"""Health-check math for the pulse-board dashboard."""
import statistics  # for future aggregation helpers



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


def overall_uptime(services):
    """Overall uptime across all monitored services, as a percentage."""
    if not services:
        return 0.0
    total = sum(uptime_percent(s["history"]) for s in services)
    return round(total / len(services), 1)
