"""ai_review.py -- instant AI code review, triggered by CI on every pull request.

Same reviewer as the on-call agent's companion, now wired into GitHub Actions:
`on: pull_request` fires this the moment a PR opens (ep5 ran it on a 5-minute
cron; this makes it instant). It reads the diff AND the checked-out code, hands
it to Claude as a senior reviewer, and posts a COMMENT review on the PR. It never
approves, and it never merges -- a human owns that.

It runs on a SELF-HOSTED runner, so Claude authenticates with your local
subscription -- no API key, no per-token cost. The tradeoff is security surface,
not dollars (see the workflow's notes on self-hosted runners + fork PRs).

Usage (from the workflow, inside the checked-out PR workspace):
  python .github/scripts/ai_review.py --repo-slug OWNER/NAME --pr <N>

From the DevOps Autopilot channel -- youtube.com/@DevOpsAutopilot
"""

import argparse
import json
import glob
import os
import shutil
import subprocess
import sys

REVIEW_MARKER = "### AI review (second opinion"   # how we spot our own review
CONTEXT_TOOLS = "Read,Grep,Glob"   # read-only: it can study the code, not edit


def find_claude():
    """Locate the Claude CLI: PATH first, then the two install locations a
    self-hosted runner may not have on its PATH."""
    exe = shutil.which("claude")
    if exe:
        return exe
    local = os.path.expanduser(r"~\.local\bin\claude.exe")
    if os.path.exists(local):
        return local
    ext = sorted(glob.glob(os.path.expanduser(
        r"~\.vscode\extensions\anthropic.claude-code-*"
        r"\resources\native-binary\claude.exe")))
    return ext[-1] if ext else "claude"

PROMPT = """You are a senior software engineer reviewing a pull request. The
repository is checked out in your working directory at the PR's revision -- you
can read any file to understand the change in context before you judge it. Use
that: confirm how the functions this diff touches actually behave elsewhere
before flagging a risk.

Review it the way you would a colleague's PR. Find the issues that matter, most
serious first. For each finding give:
  - a severity: BLOCKER, or nit
  - the file and line
  - one sentence: what's wrong and why

Prioritise correctness and security over style. If something here would ship a
bug or a vulnerability, call it a BLOCKER and say plainly you would not merge it
as-is. If it's clean, say so. End with a one-line verdict. Under 250 words.

--- the pull request diff ---
{diff}
"""


def sh(args, check=True):
    r = subprocess.run(args, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if check and r.returncode != 0:
        err = (r.stderr.strip() or r.stdout.strip())[:400]
        raise RuntimeError(f"{args[0]} exit {r.returncode}: {err}")
    return r.stdout


def already_reviewed(slug, pr):
    """True if this AI reviewer has already left a review on the PR."""
    out = sh(["gh", "pr", "view", str(pr), "-R", slug,
              "--json", "reviews"], check=False)
    try:
        reviews = json.loads(out or "{}").get("reviews", [])
    except json.JSONDecodeError:
        return False
    return any(REVIEW_MARKER in (r.get("body") or "") for r in reviews)


def review_pr(slug, pr):
    if already_reviewed(slug, pr):
        print(f"[review] PR #{pr} already has an AI review -- skipping.",
              flush=True)
        return 0
    print(f"[review] reading PR #{pr} on {slug}...", flush=True)
    diff = sh(["gh", "pr", "diff", str(pr), "-R", slug])
    if not diff.strip():
        print("[review] empty diff -- nothing to review.", flush=True)
        return 0

    # The workflow already checked the PR out here -- Claude reads the code in
    # place (read-only), no second clone.
    print("[review] handing the diff + the checked-out code to Claude "
          "(read-only -- it studies the code, never edits or approves)...",
          flush=True)
    claude = find_claude()
    review = sh([claude, "-p", PROMPT.format(diff=diff[:12000]),
                 "--allowedTools", CONTEXT_TOOLS,
                 "--permission-mode", "acceptEdits"]).strip()

    print("[review] posting the review to the PR...", flush=True)
    body = ("### AI review (second opinion -- not a vote)\n\n"
            f"{review}\n\n---\n*Posted by an AI reviewer running in CI with "
            "read-only access to the code. It comments; it never approves or "
            "merges. A human owns the merge button.*")
    # --comment submits a COMMENT review -- never --approve, never a merge.
    sh(["gh", "pr", "review", str(pr), "-R", slug, "--comment", "--body", body])
    print("[review] done. The review is on the PR, seconds after it opened. "
          "The call is yours.", flush=True)
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-slug", required=True, help="OWNER/NAME")
    ap.add_argument("--pr", required=True, help="the PR number to review")
    args = ap.parse_args()
    return review_pr(args.repo_slug, args.pr)


if __name__ == "__main__":
    sys.exit(main())
