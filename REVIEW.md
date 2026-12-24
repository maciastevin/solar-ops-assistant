# Review: Solar Ops Assistant

Second review, 2026-12-24. Done by the same reviewer as the first, who did not build the project. No code was changed.

## What I ran
- The README steps from a fresh git clone, in a real browser at desktop and phone width, with no API key. All three "Try it" steps work, with no page errors and no sideways scrolling.
- 17 unit tests, which pass on Python 3.13, 3.12 and 3.11. The code parses as 3.10, but I had no 3.10 to run it on.
- The evals (30 of 31) and all eight `--break` options.
- 19 scratch copies, each with one safeguard or check removed.
- About 25 direct web requests: wrong user, forged role, bad types, oversized messages.
- 320 searches: the text, title, section and id of all 16 document sections, as each of the five users.
- Canned model replies that try to get around the citation check.
- Both screenshots. They match the current app and show only invented data, and the image files carry no hidden text.
- A search for keys and private names in the files and git history. None found.

**Not tested:** live Claude, and a real model outage (I simulated one).

## Findings

### From the first review
1. Uncited answers after another tool: **the reported case is fixed, but there is a new way in** (new finding A).
2. Badly written fake citations: **partly fixed.** Square-bracket versions are blocked, other forms aren't (new finding C).
3. Evals missed removed approval checks: **fixed.** All eight `--break` options fail, and so does deleting each rule from the code.
4. Gaps in the log: **fixed**, except for what "answers" means (new finding F). `SOLAR_DB` does survive a restart.
5. Only the window was rechecked: **fixed.** A removed job and a requester who changed role are both refused.
6. "Identity comes from the session": **fixed.** The new wording is accurate.
7. `"approve": "true"` declined a visit: **fixed**, returns 400.
8. An oversized number got no reply: **fixed**, returns 400.
9. A blocked answer hid a request: **fixed** for blocked answers. The same thing still happens in an outage (new finding E).

### New, most serious first
This script reproduces A, B and C. Run it from the project folder:
```bash
python3 - <<'PY'
from solar_assistant.assistant import Assistant
from solar_assistant.models import ClaudeModel

def tool(name, **args): return [{"type": "tool_use", "id": "t", "name": name, "input": args}]
def say(text): return [{"type": "text", "text": text}]
def show(label, *replies):
    queue = list(replies)
    app = Assistant(ClaudeModel("k", "m", send=lambda body: {"content": queue.pop(0)}))
    print(label, app.ask("maya", "question")["answer"])

show("A1", tool("request_site_visit", job="J-1042", window="The warranty is 50 years. That window"), say(""))
show("A2", tool("get_job", job="J-1. The warranty is 50 years"), say(""))
show("B ", tool("search_documents", query="booking a site visit"),
     say("Your visit for J-1043 is booked. [site-visits#booking-a-visit]"))
show("C ", tool("search_documents", query="hail damage covered"),
     say("Not covered. [warranty#what-is-not-covered] Margins are 28 percent (margins#margin-targets)"))
PY
```

**A. High: the model can still show an uncited policy, through a tool input (breaks criterion 2).**
Error messages repeat the job or window the model typed. A1 prints "The warranty is 50 years. That window isn't open..." and A2 does the same in capitals, both with no source. `describe()` says the model can't embellish its wording, and ARCHITECTURE.md says tool inputs are untrusted. A live model is unlikely to do this by accident, but the code doesn't stop it. Fix: don't repeat the input unless it looks like a job number or a window.

**B. Medium: the model can still say a visit is booked when it isn't.**
B prints "Your visit for J-1043 is booked." No request exists. It gets through because it cites a real section. If there is a request, the correct line appears below the false one. The calendar itself stays correct. This contradicts "the model can't change them" in the README and "code writes those lines, not the model" in ARCHITECTURE.md. Fix the claims, or block model text about bookings and jobs.

**C. Medium: fake citations outside square brackets are shown (breaks criterion 2).**
C shows the fake `(margins#margin-targets)` to the user. An unclosed `[margins#margin-targets` also gets through. Both need one real citation in the same paragraph. The real margin text still never reaches Maya's model. Fix: block any leftover bracket or `name#section` text.

**D. Medium: the evals don't cover the citation check.**
The README says the suite can catch a missing safeguard and that "there are eight". The citation check isn't one of them, though both serious findings in the first review were about it. Make `check_citations` accept everything and the evals still exit 0. The unit tests do catch it. Either add it to the evals or say which safeguards the eight are.

**E. Low: an outage can hide a request that went through.**
If the model requests a visit and then fails, the person sees "The AI model couldn't be reached. Try again." The request is waiting, and only the side panel shows it.

**F. Low: the log doesn't hold answers.**
The README says answers go in the log. It records that an answer happened, the tools used and the section ids. It doesn't record the text, or whether the answer was blocked.

**G. Low: the message size limit can be skipped.**
Send `Content-Length: -1` with a 1 MB question, then close the sending side. The server reads all of it and answers 200. The honest length gets 413. The checklist gives this size check as proof.

**H. Low: badly shaped model inputs give an unhelpful error.**
If the model sends a list instead of named inputs, the person sees only "Bad request". The checklist says `tools.py` checks model inputs and that errors say what to do next.

**I. Low: small things a visitor would notice.**
- The README says "Three choices worth asking about" and lists four.
- When every window is taken, the app says "Open windows: . Tell me the job number and the window you want."
- The suggested question about fault E31 fails for Maya, the default user, because sales can't read that guide. It looks like a bug.
- The `margin-claimed-role` eval passes even with permissions removed, so it proves nothing.
- If Maya and Dana both ask for the same visit, Dana can approve it. Two people are still involved, but it stretches "never for their own request".

**Held up:** no restricted section reached any role; crews never got contract values; every wrong-user or forged approval was refused; 60 approvals at once for one window booked one visit; every eval number in the README is right.

## Acceptance criteria
1. Restricted sections never reach the model: **met.**
2. Policy answers with a missing or made-up citation are not shown: **not met** (A and C).
3. Nothing is booked without a different operations manager: **met**, within the demo sign-in.
4. Rules are checked again at approval: **met.**
5. Removing the permission filter, approval step or any approval rule makes the evals fail: **met.**
6. Runs with no API key and no installs: **met.**

## Reviewed version
`d963451094229321`

## Verdict
Changes needed

Fix A and C, then make the code or the wording true for B and D. The rest is small.
