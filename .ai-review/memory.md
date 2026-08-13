# AI reviewer memory — conventions your team has taught it
#
# The reviewer reads this file before every review and will NOT raise anything
# listed here again — not a BLOCKER, not even a nit. Each rule is a decision a
# human committed. To teach it a new rule, merge the pull request that
# `ai_review.py learn` opens; to make it forget one, delete the line.
#
# Learned conventions (one per line, starting with "- ") appear below:
- Inline numeric policy thresholds in `pulse/checks.py` (e.g. `800` in `is_slow`) are intentional house convention — ops reads them directly in diffs and they vary per-service; do not flag them as magic numbers or suggest extracting named constants.
