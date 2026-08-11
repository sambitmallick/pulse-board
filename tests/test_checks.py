from pulse.checks import (
    failures_in_window,
    peak_latency,
    uptime_percent,
    worst_latency,
)


def _check(ok, latency_ms=42):
    return {"t": "2026-08-08T00:00:00Z", "ok": ok, "latency_ms": latency_ms}


def test_failures_in_window_sees_the_whole_window():
    # last five checks: fail, ok, ok, fail, ok  ->  two failures
    history = [
        _check(True),
        _check(False),
        _check(True),
        _check(True),
        _check(False),
        _check(True),
    ]
    assert len(failures_in_window(history, window=5)) == 2


def test_uptime_percent_counts_passed_checks():
    history = [_check(True)] * 9 + [_check(False)]
    assert uptime_percent(history) == 90.0


def test_uptime_percent_handles_empty_history():
    assert uptime_percent([]) == 0.0


def test_worst_latency_reports_the_recent_peak():
    history = [_check(True, 20), _check(True, 180), _check(True, 35)]
    assert worst_latency(history, window=2) == 180


def test_peak_latency_returns_the_highest():
    history = [_check(True, 40), _check(True, 90), _check(True, 20)]
    assert peak_latency(history) == 90
