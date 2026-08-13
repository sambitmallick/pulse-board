"""ai_review.py -- instant AI code review with a MEMORY.

Same reviewer wired into GitHub Actions (`on: pull_request`, runs on the ARC
Kubernetes ephemeral runners from last episode) -- but now it remembers. Before
every review it reads `.ai-review/memory.md`, a git-tracked list of conventions
your team has taught it, and it will NOT raise any of them again. When you
overrule one of its nits, `--learn` distills your decision into a new memory
line and opens a pull request to add it -- so even the reviewer's memory goes
through a merge you approve.

It comments; it never approves, and it never merges -- a human owns that.

Usage (from the workflow, inside the checked-out PR workspace):
  python .github/scripts/ai_review.py review --repo-slug OWNER/NAME --pr <N>
  python .github/scripts/ai_review.py learn  --repo-slug OWNER/NAME --pr <N>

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
MEMORY_PATH = ".ai-review/memory.md"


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


def read_memory():
    """The team conventions the reviewer has been taught. Git-tracked, so every
    line is a decision a human committed."""
    if os.path.exists(MEMORY_PATH):
        with open(MEMORY_PATH, encoding="utf-8") as f:
            lines = [ln for ln in f.read().splitlines()
                     if ln.strip().startswith("-")]
        return "\n".join(lines)
    return ""


PROMPT = """You are a senior software engineer reviewing a pull request. The
repository is checked out in your working directory at the PR's revision -- you
can read any file to understand the change in context before you judge it.
{memory_section}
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

MEMORY_SECTION = """
--- YOUR TEAM'S LEARNED CONVENTIONS (read this first) ---
Past reviews taught you the rules below. They are settled team decisions. Do NOT
raise any of them again -- not as a BLOCKER, not even as a nit. Everything else is
fair game.
{memory}
--- end conventions ---
"""

LEARN_PROMPT = """A teammate overruled one of the comments in your code review.
Below is the review you posted and the teammate's reply. Distill their decision
into ONE durable memory line -- a team convention phrased so a future review
knows exactly what NOT to flag. Be specific about the file or pattern. Output
ONLY the bullet, starting with "- ". No preamble, no quotes.

--- your review ---
{review}

--- the teammate's reply ---
{reply}
"""


def sh(args, check=True):
    r = subprocess.run(args, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if check and r.returncode != 0:
        err = (r.stderr.strip() or r.stdout.strip())[:400]
        raise RuntimeError(f"{args[0]} exit {r.returncode}: {err}")
    return r.stdout


def already_reviewed(slug, pr):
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

    memory = read_memory()
    if memory.strip():
        n = len(memory.splitlines())
        print(f"[review] loaded memory: {n} learned convention(s) -- "
              "the reviewer will not re-flag these.", flush=True)
        mem_section = MEMORY_SECTION.format(memory=memory)
    else:
        print("[review] memory is empty -- nothing learned yet.", flush=True)
        mem_section = ""

    print("[review] handing the diff + the checked-out code to Claude "
          "(read-only -- it studies the code, never edits or approves)...",
          flush=True)
    claude = find_claude()
    review = sh([claude, "-p",
                 PROMPT.format(memory_section=mem_section, diff=diff[:12000]),
                 "--allowedTools", CONTEXT_TOOLS,
                 "--permission-mode", "acceptEdits"]).strip()

    print("[review] posting the review to the PR...", flush=True)
    body = ("### AI review (second opinion -- not a vote)\n\n"
            f"{review}\n\n---\n*Posted by an AI reviewer running in CI with "
            "read-only access to the code. It remembers your team's conventions "
            "(`.ai-review/memory.md`); it comments, but never approves or "
            "merges. A human owns the merge button.*")
    sh(["gh", "pr", "review", str(pr), "-R", slug, "--comment", "--body", body])
    print("[review] done. The review is on the PR. The call is yours.",
          flush=True)
    return 0


def _my_review_body(slug, pr):
    out = sh(["gh", "pr", "view", str(pr), "-R", slug, "--json", "reviews"])
    for r in json.loads(out or "{}").get("reviews", []):
        if REVIEW_MARKER in (r.get("body") or ""):
            return r["body"]
    return ""


def _human_reply(slug, pr):
    """The most recent PR comment that isn't ours -- the teammate's decision."""
    out = sh(["gh", "pr", "view", str(pr), "-R", slug, "--json", "comments"])
    comments = json.loads(out or "{}").get("comments", [])
    human = [c for c in comments
             if REVIEW_MARKER not in (c.get("body") or "")
             and "ai-memory" not in (c.get("body") or "")]
    return human[-1]["body"] if human else ""


def learn_from_pr(slug, pr):
    """Read the teammate's reply to our review, distill the convention, and open
    a pull request that adds it to memory -- a merge the team still approves."""
    review = _my_review_body(slug, pr)
    reply = _human_reply(slug, pr)
    if not review or not reply:
        print("[learn] need both my review and a human reply on the PR -- "
              f"review:{bool(review)} reply:{bool(reply)}.", flush=True)
        return 1
    print("[learn] a teammate overruled a comment. Distilling the lesson...",
          flush=True)
    claude = find_claude()
    lesson = sh([claude, "-p",
                 LEARN_PROMPT.format(review=review[:4000], reply=reply[:2000]),
                 "--permission-mode", "acceptEdits"]).strip()
    lesson = next((ln for ln in lesson.splitlines()
                   if ln.strip().startswith("-")), lesson).strip()
    print(f"[learn] new memory line:\n    {lesson}", flush=True)

    branch = f"ai-memory/learn-from-pr-{pr}"
    sh(["git", "checkout", "-B", branch])
    os.makedirs(os.path.dirname(MEMORY_PATH), exist_ok=True)
    with open(MEMORY_PATH, "a", encoding="utf-8") as f:
        f.write(lesson + "\n")
    sh(["git", "add", MEMORY_PATH])
    sh(["git", "commit", "-m", f"chore(ai-memory): learn from PR #{pr}\n\n{lesson}"])
    sh(["git", "push", "-u", "origin", branch, "--force"])
    pr_body = ("The reviewer learned a convention from a teammate's feedback on "
               f"#{pr} and proposes adding it to its memory.\n\n"
               f"**New rule:**\n> {lesson}\n\n"
               "Merge to teach it; close to forget. Even the reviewer's memory "
               "is a pull request you approve.")
    sh(["gh", "pr", "create", "-R", slug, "--base", "main", "--head", branch,
        "--title", f"chore(ai-memory): remember the lesson from PR #{pr}",
        "--body", pr_body])
    print("[learn] opened a memory pull request. Merge it to remember.",
          flush=True)
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", nargs="?", default="review",
                    choices=["review", "learn"])
    ap.add_argument("--repo-slug", required=True, help="OWNER/NAME")
    ap.add_argument("--pr", required=True, help="the PR number")
    args = ap.parse_args()
    if args.mode == "learn":
        return learn_from_pr(args.repo_slug, args.pr)
    return review_pr(args.repo_slug, args.pr)


if __name__ == "__main__":
    sys.exit(main())
