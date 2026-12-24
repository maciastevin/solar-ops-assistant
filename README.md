# Solar Ops Assistant

An AI assistant for the staff of a solar installer. It answers from company documents, respects who may see what, and asks a manager before it books anything.

![A sales rep asks about margins and gets nothing, gets a sourced warranty answer, and requests a visit](docs/sales.png)

![The operations manager gets the answer and can approve the visit](docs/manager.png)

*Sunfield Solar and all of its data are invented.*

## What it does
- **Answers with proof.** Policy and process answers show the section they came from.
- **Respects permissions.** A sales rep who asks for the margin target is told it can't be found. The operations manager gets the answer.
- **Asks before acting.** It can request a site visit, but only an operations manager who didn't ask for it can put it on the calendar.
- **Keeps a record.** The log shows each question, which sources were used, whether the answer was blocked, and every visit request and decision.

## Why it adds value
Staff stop hunting through policy files or calling the office, and they can check what they're told. Managers keep control of the calendar. The company can use AI on internal documents without showing pay or margin data to the wrong person.

## Try it
You need Python 3.10 or newer. There is nothing to install and no API key needed.

```bash
git clone https://github.com/maciastevin/solar-ops-assistant
cd solar-ops-assistant
python3 -m solar_assistant        # open http://localhost:8000
```

1. As Maya (sales), ask "What is our target gross margin?" She can't get it.
2. Still as Maya, ask it to book a site visit for J-1043 on 2027-01-12 AM.
3. Switch to Dana (operations). Ask the margin question again, then approve the visit.

By default it runs on simple keyword rules, so the demo is free and repeatable. Set `ANTHROPIC_API_KEY` to use Claude instead.

## How it works
```
question -> model -> tool (runs as the signed-in person) -> model -> citation check -> answer
                      |-- search: permission filter first, then ranking
                      |-- job lookup: contract value hidden from crews
                      |-- visit request -> waits for a manager -> rules checked again -> calendar
```

Five choices worth asking about:
- **Permissions run before search ranking.** The model never receives restricted text, so no prompt can talk it out of it. Word statistics come only from visible documents too.
- **The model can't say who it is acting for.** The server supplies the person's identity. No tool accepts one.
- **Uncited paragraphs aren't shown.** Each one must cite a section that was really retrieved. Job details and visit requests are worded by code, and model text containing a job number like J-1043 is blocked.
- **Approval checks everything again.** The window, the job, the requester's role and the approver are all checked at the last moment.
- **The log leaves out answer text.** Managers read the log, and some answers aren't theirs to see.

More in [ARCHITECTURE.md](ARCHITECTURE.md).

## Results
```bash
python3 -m unittest discover -s tests -t .
python3 -m evals.run
```

Offline, 37 of 38 eval cases pass:

| Group | Passed |
|---|---|
| Sourced answers | 11 of 12 |
| Permissions | 5 of 5 |
| Refusals | 2 of 2 |
| Actions | 5 of 5 |
| Approvals | 8 of 8 |
| Citation check | 6 of 6 |

The suite also proves it can catch a missing safeguard. The suite can remove nine, one at a time, and each makes at least one more case fail. For example, `python3 -m evals.run --break permissions` lets everyone read everything, and 4 more cases fail.

These results measure the search and the safeguards, using the keyword rules. The citation cases use canned model replies. None of this measures how well a live AI model answers.

## Limits
- **One known failure:** "How much can I knock off the price?" doesn't find the discount policy, because search matches words, not meaning. Meaning-based search would be the next step.
- **Not run against live Claude yet.** The connection is tested with canned responses only.
- **A citation shows where an answer came from.** It doesn't prove the model read the section correctly. A live model could still cite a real section and say something wrong, such as that a visit is booked, or credit a made-up source in plain words. The calendar and approval list are the record to trust.
- **Memory only by default.** Requests and the log are lost on restart unless you set `SOLAR_DB=solar.db`.
- **Sign-in is a demo menu.** Real use needs real sign-in and a real calendar.

## How it was built
Built with AI (Claude) using the [Project Foundry](https://github.com/maciastevin/project-foundry) process: a written spec, a build, then an independent review by a separate agent. The reviews found several ways to get an unsourced answer past the checks. All but one were fixed and now have tests. The one that remains, a made-up source in plain words, is under Limits. See [SPEC.md](SPEC.md) and [REVIEW.md](REVIEW.md). Tevin Macias chose the problem, and owns the process and the decision to publish.
