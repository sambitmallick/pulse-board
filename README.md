# pulse-board

A tiny status dashboard for the services we monitor: uptime, recent failures,
and worst-case latency over the last 24 hours, checked hourly.

Built on the [DevOps Autopilot](https://www.youtube.com/@DevOpsAutopilot)
channel, where AI runs the pipeline and we check its work.

## Run it

    pip install -r requirements.txt
    python app.py

Then open http://127.0.0.1:5000.

## Test it

    pip install pytest
    pytest

## Pipeline

GitHub Actions: lint (ruff) → test (pytest) → package check.

## Status
All services monitored hourly. See the dashboard for live uptime.

