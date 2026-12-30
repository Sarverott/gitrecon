# Devlog

The talk between the owner and the agents, and the plan that comes of it. The shape is the one of every BOS project,
so `task bos -- devlog state` reads these files as data.

| File | Holds | Written by |
| --- | --- | --- |
| [VISION](VISION.md) | why the project exists, and its principles | agents, from the owner's words |
| [ROADMAP](ROADMAP.md) | seasons, phases, steps, and how they become versions | agents, from the owner's words |
| [TODO](TODO.md) | the checklist: `## Phase <n>: <title>` and its items | agents tick an item in the commit that finishes it |
| [BRAINSTORM](BRAINSTORM.md) | open questions `## Q<n>. <title>`, each with a *Lean* | agents ask, the owner decides |
| [PROPOSALS](PROPOSALS.md) | ideas for debate, `PP<n>` | anyone |
| [ORDERS](ORDERS.md) | the owner's answers to `Q<n>`, below the line | **the owner** |
| [INQUIRIES](INQUIRIES.md) | what the owner asks for, in their own words, below the line | **the owner** |
| `scrapnote-<UNIXUSAT>.md` | notes of a round, not sorted (`task scrapnote`) | anyone |

## How it moves

1. The owner writes below the line in ORDERS or INQUIRIES - or says it in a chat, which counts the same.
2. An agent turns it into the plan: ROADMAP, TODO, an issue for every topic.
3. The words move **unchanged** into the [changelog](../changelog/README.md) with what was decided. ORDERS and INQUIRIES go back to
   their header; answered questions leave BRAINSTORM.
4. Then the work: one step, one commit.

Numbers `Q<n>` and `PP<n>` are given once. A question is never settled in code before the owner answered it.

Beside it: `openspec/` holds what a feature must do and how it was designed; the almanac holds what went wrong; agents'
own findings and views are in `docs/.agents/`.
