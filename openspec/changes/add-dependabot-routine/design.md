# Design

- **BOS's `feeders`.** The settings had a word for this already; `flow.py` now reads it, and the comparison covers it.
- **Checks are started by us.** A run started by Dependabot has a token that only reads, so `take` dispatches the checks,
  as the loop does for its own pull requests.
- **`pull_request_target` runs our code only.** It is needed for a token that can turn a pull request. It checks out the
  default branch and calls the API, nothing else.
- **Counts, not alerts.** The pull request is public; what an open alert describes is not.
- **A refused review does not stop the week.** It needs a Copilot licence with code review; on 2026-12-30 GitHub answered
  that the account has none (`ACTOR_INELIGIBLE`), while `gh pr edit --add-reviewer @copilot` reported success. The run warns and goes on.
- **Skills adapted, not copied.** The originals hold other languages, scripts and attack payloads. An agent follows
  whatever is in its skills, so they were read and cut to what this repository has.
