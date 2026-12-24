# Solar Ops Assistant: checklist

Finish each line with ` -> ` and proof (`[x]`) or why it doesn't apply (`[-]`).

- [x] Runs from a fresh copy by following the README, with nothing left out -> README Try it, standard library only
- [x] Keys and passwords stay out of the code and out of git history -> key is read from ANTHROPIC_API_KEY; .env is git-ignored
- [x] Every input from a person, file, network or model is checked before use -> server.py checks types and size; tools.py checks the format of model inputs; test_bad_input and test_model_cannot_speak_through_a_tool_input
- [x] Automated tests cover the main path and the worst failure -> tests/test_app.py and evals/run.py
- [x] Errors tell the person what happened and what to do next -> store.py ActionError messages; server.py model outage message
- [x] Dependencies are few, pinned, and have licenses that allow this use -> none beyond Python
- [x] All sample data is invented -> Sunfield Solar, its people, jobs and policies are made up
- [x] Permissions are enforced in code, before data reaches the model -> knowledge.py visible(); evals group permissions
- [x] The model never decides who it is acting for -> tools.py has no identity input; the server supplies the user
- [x] Anything hard to undo waits for a person to approve it -> store.py request_visit() then decide(); evals group approvals
- [x] Text from documents, web pages and tools is treated as data, not instructions -> system prompt says so; the real limits are the citation check, permission filter and approval step
- [x] Steps, time and spending per run have hard limits -> 5 steps, 60 second timeout, 1,024 output tokens per step
- [x] Evals cover right answers, refusals, permissions and actions -> evals/cases.json, six groups
- [x] Removing a safeguard makes the evals fail -> test_suite_notices_every_missing_safeguard
- [x] What the agent did can be traced afterwards -> audit log and the What it did panel
- [x] Usable at phone width and on a large screen -> index.html stacks at 800px; checked in a browser at 390px and 1120px wide
- [x] Every server request checks who the person is and what they may do -> server.py user() and state(); test_people_see_only_their_part
- [x] Text from people or models is shown as text, never run as code -> index.html uses textContent everywhere, never innerHTML
