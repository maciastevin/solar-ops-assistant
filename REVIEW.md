# Review: Solar Ops Assistant

Reviewed 2026-12-24 by a separate agent that did not build it. No code was changed.

## What I ran
- The unit tests (13 pass on Python 3.13 and on 3.11), the evals (23 of 24), and both `--break` modes. Python 3.10 itself wasn't available; the code parses as 3.10.
- The web app on port 8155 with no API key: the three "Try it" steps' questions and request, plus about 25 direct HTTP calls trying to approve as the wrong person, forge a role, or send bad input. I called the API with curl and did not click through the page in a browser.
- Every document's text, title, section and id as a search, for all five users.
- Canned model replies, to see what gets past the citation check. Live Claude was not run.
- Six copies of the code, each with one safeguard removed, to see whether the evals and unit tests notice.
- A read of both screenshots and a search for keys, private names and real data.

## Findings

**1. High: uncited, made-up policy answers can be shown (breaks criterion 2).**
The check only requires a citation if a search returned something. If the model calls any other tool, even an unknown one, it can then say anything. This also works after a search that found nothing. The offline rules don't do this; a live model could. Run from the project folder:
```bash
python3 - <<'PY'
from solar_assistant.assistant import Assistant
from solar_assistant.models import ClaudeModel
replies = [[{"type": "tool_use", "id": "t", "name": "list_open_windows", "input": {}}],
           [{"type": "text", "text": "The warranty is 50 years."}]]
app = Assistant(ClaudeModel("k", "m", send=lambda body: {"content": replies.pop(0)}))
print(app.ask("maya", "How long is the warranty?")["answer"])
PY
```
It prints "The warranty is 50 years." with no source. Expected: the "couldn't back that answer up" message.

**2. High: a made-up citation gets through if it is written slightly differently (breaks criterion 2).**
Only lowercase `[name#section]` is recognized. After a hail search, this reply is shown, with the fake citations still in the text: `Not covered [warranty#what-is-not-covered]. Extra [Margins#Margin-Targets] [margins]`. A reply with one real citation can also carry other claims with no citation. To reproduce, use the script above with a `search_documents` call for "hail damage covered" and that reply.

**3. Medium: the evals don't notice when the real approval checks are removed (criterion 5 is only partly true).**
`--break approval` makes the request step book directly. It doesn't touch the approval code. In `store.py`, `decide()`, I replaced each of these conditions with `False`, one at a time: the operations-only check, the own-request check, and the window recheck. The evals still exited 0 each time. The unit tests caught all three, so the gap is in the evals and the claim, not in the safeguard.

**4. Medium: the README says every question, request and decision is logged. That isn't so.**
- If the model can't be reached, the question isn't logged.
- If a second person requests the same job and window, they are told "I've asked for a visit", but their request isn't recorded.
- The log is kept in memory, so it is lost when the app restarts. Limits doesn't say this.
- Refused approval attempts aren't logged either. The README doesn't clearly promise that, but a reader would expect it.

**5. Medium: only the window is rechecked at approval.**
The README says "Approval checks the rules again." If the job has been removed, or the requester no longer has a role that may ask, approval still books the visit. The demo has no way to change jobs or roles while running, so I changed them in memory to test this.

**6. Low: "Identity comes from the session" overstates it.**
There is no session. The server trusts an `x-demo-user` header, so anyone who can reach the port can send `dana` and approve. Limits does say sign-in is a demo menu, and the app only listens on this computer. The true claim is that identity never comes from the model.

**7. Low: a wrong type in an approval call declines the visit.**
`{"id": 2, "approve": "true"}` sent by a manager returns 200 and permanently declines the request. It should return 400.

**8. Low: an oversized number gets no reply.**
`{"id": 1e999, "approve": true}` drops the connection with no response. It should return 400.

**9. Low: a blocked answer can hide a request that went through.**
If a model requests a visit, searches, and then forgets a citation, the person sees only "I'm not going to guess" while the request is waiting for approval.

**Held up:** no restricted section reached any role; crews never got the contract value; every wrong-user or forged approval over HTTP was refused; 60 approvals at once for one window booked one visit; all README eval numbers match. I found no keys, client names or real company data. The only real name is the owner's, in the README credit.

## Acceptance criteria
1. Restricted sections never reach the model: **met.**
2. Missing or made-up citations are not shown: **not met** (findings 1 and 2).
3. Nothing is booked without a different operations manager: **met**, within the demo sign-in (finding 6).
4. Rules are checked again at approval: **partly met.** Window, approver role and own-request are checked; job and requester role are not (finding 5).
5. Removing a safeguard makes the evals fail: **partly met.** True for permissions and direct booking, not for the approval checks (finding 3).
6. Runs with no API key and no installs: **met.**

## Coordinator notes
Ways a project could skip a gate in `foundry.py`. I tried these on a throwaway project unless noted. They don't affect the verdict on this project.
- **Changes after review or approval aren't noticed.** I edited code after both and it still advanced to public. Saving a fingerprint of the files at review and approval would fix this.
- **Anyone can write the Pass.** Nothing ties `REVIEW.md` to the reviewer. If a file has two Verdict sections, the last one wins, so "Changes needed" followed by "Pass" passes.
- **Any agent can run `approve`, with any name.** The README admits the name isn't verified. `approve` also doesn't recheck the earlier gates.
- **`stage` can be edited by hand** in `project.json`. `status` then shows "public" without checking. Only a written rule forbids it.
- **The test command can be anything.** `["true"]` passes, and so does one word under each spec and README heading.
- **The private-names check is skipped silently** when `private-terms.txt` is missing, and it is missing now. So this project's build gate has not checked for any private names.
- **The leak scan has gaps.** It missed Google and Slack style keys, a key in a UTF-16 file, and a private term in a file name. From reading the code, it also skips images and anything outside the project folder.

## Verdict
Changes needed

Fix findings 1 and 2, then make the README and evals match the code for 3, 4 and 5.
