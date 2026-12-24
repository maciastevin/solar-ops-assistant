# Review: Solar Ops Assistant

Check after the move to its own repo, 2026-12-24, by an AI agent that did not build the project. The app already passed an earlier review. No code was changed during this one.

## What I ran
**What changed since the last review:** only the README's clone commands and Project Foundry link, a new `.gitignore`, and a new test workflow. The app, tests, evals, data and screenshots are identical to the version that passed.

**In this review, from a fresh local clone with no API key:**
- All 22 unit tests, on Python 3.11, 3.12 and 3.13. All pass.
- The evals: 37 of 38 pass, matching the README's table. The one failure is the one the README names.
- All nine `--break` options. Each makes at least one more case fail. With permissions off, 4 more fail, as the README says.
- The three "Try it" steps in Chrome. All work.
- Web requests from the wrong people. Sales, crew and finance can't approve a visit, and neither can a manager who also asked for it.
- Eight safeguards removed from the code, one at a time, in scratch copies. The tests failed every time.
- The workflow's two commands, on the Python version it names (3.12). Both succeed.
- A search of every file and commit for keys, private names and the old folder location. No keys or private names. The old location appears only in earlier versions of the README.

**From earlier reviews, not repeated:** about 35 model sentences aimed at the citation check, 320 searches as all five users, 20 safeguards removed, simulated model failures, 40 approvals at once, and recreating both screenshots.

**Not tested:**
- The README's two GitHub links and the workflow running on GitHub. Both repos are still private, and this one is empty.
- Live Claude, a real model outage, and Python 3.10.

## Findings
Nothing new is wrong with the app. Two small issues from the last review are still there.

**1. Low: the job number check can block a correct answer.**
A sourced sentence such as "On every job, 2 people must be on site" is refused, because "job" is followed by a number. It fails safely. The last review found that none of the current documents trigger it, but a live model's own wording might. From the project folder:
```bash
python3 -B -c '
from solar_assistant.assistant import Assistant
text = "On every job, 2 people must be on site. [roof-safety#before-climbing]"
print(Assistant.check_citations(text, {"roof-safety#before-climbing": 1}) or "blocked")'
```

**2. Low: a model could still name a job another way.**
"Job number 1043 is booked" gets through if the paragraph has a real citation. To see it, put that sentence in the command above. The README's Limits already warn that a model could wrongly say a visit is booked. The calendar and approval list stay correct.

**To check when publishing:** the clone command and the Project Foundry link only work for other people once both repos are public.

## Acceptance criteria
1. Restricted sections never reach the model: **met.**
2. Every paragraph cites a retrieved section, with no made-up section ids: **met.**
3. Nothing is booked without a different operations manager: **met**, within the demo sign-in.
4. Rules are checked again at approval: **met.**
5. Removing any listed safeguard makes the evals fail: **met.**
6. Runs with no API key and nothing to install beyond Python: **met.**

## Reviewed version
`a543ae4a2cee9bfc`

## Verdict
Pass

Nothing I tested contradicts an acceptance criterion or a README claim. The main thing still unproven is how it behaves with a live AI model, and the README says so.
