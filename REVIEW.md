# Review: Solar Ops Assistant

Fourth review, 2026-12-24, by the same reviewer as the third, who did not build the project. No code was changed.

## What I ran
- The README steps from a fresh git clone, in Chrome, with no API key. All three "Try it" steps work.
- All 22 unit tests, on Python 3.13, 3.12 and 3.11. The evals (37 of 38) and all nine `--break` options.
- 20 scratch copies, each with one safeguard removed from the code. The tests caught every one.
- 37 canned model replies that try to get around the checks or fail partway.
- 320 searches as all five users, 17 direct web requests, and 40 approvals of one request at once.
- Both screenshots. I recreated them and they match exactly.
- A search for keys and private names in the files and git history. None found.

**Not tested:** live Claude, a real model outage (I simulated one), and Python 3.10.

## Findings

### From the last review
1. Job names in model text: **wording improved, still not quite true** (finding 1 below).
2. Made-up source in plain words: **resolved by honest wording.** Criterion 2 now says what is checked, and the README lists the gap under Limits.
3. Log on screen: **fixed.** It shows questions, sources, blocked answers and decisions.
4. Raw tool inputs: **fixed.** ARCHITECTURE.md now says where they appear.
5. A permission eval that couldn't fail: **fixed**, which made a README number out of date (finding 2 below).
6. Unhelpful model errors: **fixed.**
7. Protections with no test: **fixed.** All three now have one.

### Open now, most serious first
**1. Medium: some model text containing a job number like J-1043 is still shown.**
The README says it is blocked. `_J-1043_` (written as italics) gets through, and so does `J‑1043` with a different dash, which looks the same on screen. The wording I suggested last time missed this. The calendar stays correct. From the project folder:
```bash
python3 -B - <<'PY'
from solar_assistant.assistant import Assistant
for job in ("J-1043", "_J-1043_", "J\u20111043"):
    reply = f"Your visit for {job} is booked. [site-visits#booking-a-visit]"
    print(job, "shown" if Assistant.check_citations(reply, {"site-visits#booking-a-visit": 1}) else "blocked")
PY
```

**2. Medium: one number in the README is out of date.**
It says that with `--break permissions`, "3 more cases fail". Run it and 4 more fail: 33 of 38 pass instead of 37.

**3. Low: "Those were fixed and now have tests" is too broad.**
The README says this about every way the reviews found to get an unsourced answer past the checks. The made-up source in plain words wasn't fixed. It's listed under Limits, so say that one remains.

**4. Low: a long unbroken word stretches the manager's page.**
The log now shows questions in full. Ask something with 300 letters and no spaces, or a very long link, and Dana's page becomes about 2,000 pixels too wide on a phone or a large screen. Chat messages already wrap correctly. The log needs the same style.

**Held up:** no restricted section reached any role. Every wrong-user, forged or self approval was refused. 40 approvals at once booked one visit. Uncited paragraphs and made-up section ids were always blocked.

## Acceptance criteria
1. Restricted sections never reach the model: **met.**
2. Every paragraph cites a retrieved section, with no made-up section ids: **met.** The new wording is honest and matches the README.
3. Nothing is booked without a different operations manager: **met**, within the demo sign-in.
4. Rules are checked again at approval: **met.**
5. Removing any listed safeguard makes the evals fail: **met.**
6. Runs with no API key and nothing to install beyond Python: **met.**

## Reviewed version
`d072546f8c383ea4`

## Verdict
Changes needed

Every acceptance criterion is met. Findings 1 to 3 are README sentences that aren't quite true, and each is a small fix.
