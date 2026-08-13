# AI reviewer memory — conventions your team has taught it
#
# The reviewer reads this file before every review and will NOT raise anything
# listed here again — not a BLOCKER, not even a nit. Each rule is a decision a
# human committed. To teach it a new rule, merge the pull request that
# `ai_review.py learn` opens; to make it forget one, delete the line.
#
# Learned conventions (one per line, starting with "- ") appear below:
- Team convention: numeric policy thresholds (e.g. `800` in `is_slow`) are kept inline in `pulse/checks.py` on purpose so ops can eyeball them in diffs, and they change per-service — do not flag inline threshold literals in that module as magic numbers or suggest extracting them to named constants.
