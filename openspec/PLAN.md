# Plan

What is open, in which order it is best taken, and what has to be decided first. The reasons are in
[#104](https://github.com/Sarverott/gitrecon/issues/104); each change holds its own proposal, design and tasks.
Progress is not repeated here: `openspec list` and the issues show it.

## How a change travels

1. An issue says what is needed and when it is done.
2. A topic branch brings the change (`openspec/changes/<name>/`) together with its code, in one pull request.
3. A capability touched for the first time gets a `baseline-<capability>` change: what holds today, nothing improved.
4. Once merged, the owner archives: the baseline first, then what builds on it (`openspec archive NAME`). That
   moves the requirements into `openspec/specs/`.

## Milestones

### 1. It moves again

| Issue | What | Change |
| --- | --- | --- |
| #93, #118 | browser commits on `master` do not stop the loop | none: repair |
| #103 | tests cannot write into the real repository | none: repair |
| #102 | generated agent folders leave the root | none: tidying |
| #101 | topic branches, one pull request each | none: rules of the work |
| #100 | this plan and the baselines | the four `baseline-*` |

### 2. It sees more

| Issue | Change | Builds on |
| --- | --- | --- |
| #94 stars | `add-star-ties` | `baseline-outward-ties` |
| #95 links | `add-link-ties` | `baseline-outward-ties`; stars stand before links in the list |
| #98 a token per owner | `add-owner-tokens` | `baseline-github-access` |

### 3. It understands more

| Issue | Change | Builds on |
| --- | --- | --- |
| #96 Go, Rust, Java | `add-module-imports` | `baseline-file-imports` |
| #97 network analysis | `add-network-analysis` | `baseline-owner-network`; sees more with #98 |

### 4. It keeps

| Issue | Change | Builds on |
| --- | --- | --- |
| #99 catalog of an author | `add-author-catalog` | - |
| to be opened | relations in the map dataset | shapes settled by #94, #95, #97 |
| to be opened | cloning into the author's dataset | the catalog, and the decisions below |

### 5. It joins BOS

| Issue | What | Change |
| --- | --- | --- |
| #138 | one settings format, the `bos` command, the element file | `add-bos-settings` |
| #139 | the almanac: rules and incidents as data | `add-almanac` |
| #148 | Dependabot's routine, Jarvis reviews | `add-dependabot-routine` |
| #149 | the devlog and the agents' place | - |
| #150 | the almanac's four parts | - |
| #151 | workflows call shared tasks | - |
| #152 | the wiki in six languages | - |
| #153 | one format for the code | - |
| #154 | a file per command, packages instead of long modules | - |
| #155 | the project board follows the devlog | - |
| to be opened | `flow.py` replaced by `bos flow` | once BOS starts checks, keeps draft stacks and attaches issues |
| to be opened | the branch rules of #101 proposed to BOS | once they have been used for a few rounds |

## To be decided by the owner

| Question | Holds up | Leaning |
| --- | --- | --- |
| `development` -> `revision`: by itself or by a person? | how often a release happens | a person |
| May agents commit and open pull requests on their own branches? | #101 | yes; never merge |
| Whole history or working trees in the author's dataset? | cloning into it | whole history: it shows how the work grew |
| Repositories without a licence in that dataset? | publishing it | give them a licence first |
| LLM interfaces | CaptorLex step 3 | still on hold |

## Not planned

A server, a model runner, profiles of people, anything published without being asked for.
