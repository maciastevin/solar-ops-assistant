# Solar Ops Assistant: architecture

## Diagram
```
browser -> server.py -> assistant.py -> model (offline rules or Claude)
 (demo      who is        agent loop,      |
  sign-in)  asking        citation check   v
                             ^         tools.py -> knowledge.py  permission filter, then ranking
                             |             |
                             +-------------+-----> store.py      requests, approval rules, calendar, log
```
The trust boundary is around the model. Its text and its tool inputs are both treated as untrusted.

## Choices
| Choice | Instead of | Why |
|---|---|---|
| Python standard library | FastAPI and an AI framework | Runs with nothing to install, and every step is readable |
| Word search (BM25) | Meaning-based search with a vector database | Easy to inspect and enough for eight documents. It misses paraphrases, which the evals show |
| SQLite | A hosted database | One file, real transactions, no setup |
| Offline rules as the default model | Requiring an API key | Anyone can run it, and tests give the same result every time |

## Data
Documents list the roles that may read them. Jobs and people are in `data/company.json`. Requests, visits and the log are in SQLite. They stay in memory unless `SOLAR_DB` names a file.

## Security
- **A person asks for something they can't see:** restricted sections are removed before search, so the model never gets them.
- **The model claims to be someone else:** no tool accepts an identity.
- **The model invents a policy:** every paragraph must cite a section that was really retrieved, or the answer is blocked. Tool inputs must match an exact format and are left out of the answer when they don't. The raw input still shows in the technical "What it did" panel.
- **The model misreports a job or a request:** code writes those lines, and model text containing a job number like J-1043 is blocked. A wrong sentence in a paragraph with a real citation can still get through.
- **Someone approves what they shouldn't:** six named rules run at the moment of approval.

## Failures
- **Model is down:** the person sees "couldn't be reached", and the question is still logged. If a visit was already requested, they're told that too.
- **Model loops:** it stops after five steps.
- **Two managers approve one window:** one succeeds, and the other is told it was taken.
