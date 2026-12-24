# Review: Solar Ops Assistant

Final check, 2026-12-24, by the same reviewer as the third and fourth reviews, who did not build the project. No code was changed.

## What I ran
- The README steps from a fresh git clone, in Chrome, with no API key. All three "Try it" steps work.
- All 22 unit tests, on Python 3.13, 3.12 and 3.11. The evals (37 of 38) and all nine `--break` options, which each fail the suite as they should.
- About 35 model sentences aimed at the citation and job number checks, and 320 searches as all five users.
- Both screenshots. I recreated them and they match exactly.
- In the fourth review, on code that has changed very little since: 20 safeguards removed one at a time, simulated model failures, forged web requests, and 40 approvals at once.

**Not tested:** live Claude, a real model outage, and Python 3.10.

## Findings

### From the last review
1. Job numbers getting past the check: **fixed.** Italics, other dashes, "J 1043" and "job 1043" are now blocked. Putting the old rule back makes a test fail.
2. Out-of-date number in the README: **fixed.** It says 4 more cases fail, and 4 do.
3. "Those were fixed" was too broad: **fixed.** The README names the one that remains.
4. Long words stretching the manager's page: **fixed** at phone and desktop width.

### Still open, both small
**1. Low: the job number check can block a correct answer.**
A sourced sentence such as "On every job, 2 people must be on site" is refused, because "job" is followed by a number. It fails safely, and none of the current documents trigger it. A live model's own wording might. From the project folder:
```bash
python3 -B -c '
from solar_assistant.assistant import Assistant
text = "On every job, 2 people must be on site. [roof-safety#before-climbing]"
print(Assistant.check_citations(text, {"roof-safety#before-climbing": 1}) or "blocked")'
```

**2. Low: a model could still name a job another way.**
"Job number 1043" or the customer's name gets through if the paragraph has a real citation. The README's Limits already warn that a model could wrongly say a visit is booked. The calendar and approval list stay correct.

## Acceptance criteria
1. Restricted sections never reach the model: **met.**
2. Every paragraph cites a retrieved section, with no made-up section ids: **met.**
3. Nothing is booked without a different operations manager: **met**, within the demo sign-in.
4. Rules are checked again at approval: **met.**
5. Removing any listed safeguard makes the evals fail: **met.**
6. Runs with no API key and nothing to install beyond Python: **met.**

## Reviewed version
`60e161394ebc539b`

## Verdict
Pass

I found nothing that contradicts an acceptance criterion or a README claim. The main thing still unproven is how it behaves with a live AI model, and the README says so.
