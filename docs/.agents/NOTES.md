# NOTES

Findings by the agents working here, newest on top.

## 2026-12-30 · Cleo · asking Copilot for a review

- `gh pr edit N --add-reviewer @copilot` exits 0 and prints the address of the pull request, although nobody was asked.
  `POST /repos/{owner}/{repo}/pulls/N/copilot-code-review` answers honestly: 422, `ACTOR_INELIGIBLE`, no licence with
  code review.
- Lesson for any tool: after asking for something, look whether it is there.

## 2026-12-30 · Cleo · counting alerts

- `gh api .../dependabot/alerts` without `--paginate` returned 4 open alerts of 11, because open and closed ones share the
  pages. I had reported 4. Ask with `state=open`, and page through.

## 2026-12-30 · Cleo · skills from elsewhere

- Of the starred collections five hold security skills, together thousands of files. A skill is an order to an agent, so
  adding one is adding code nobody compiles. Two were read and rewritten for this repository; the others were only listed,
  not judged.
