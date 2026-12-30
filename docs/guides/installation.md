# Installation

## Needs

- [uv](https://docs.astral.sh/uv/) - Python ≥ 3.12 and all dependencies
- [Task](https://taskfile.dev) - every routine is a task (`task help`)
- Node.js (22.18 or newer) + npm - for the git hooks (husky) and the `bos` command
- optional: [GitHub CLI](https://cli.github.com) (its login is used as a token),
  [Ollama](https://ollama.com) for [[digest]]s, a Hugging Face account with write access
  to the [[atlas]]

## Setup

```sh
git clone https://github.com/Sarverott/gitrecon.git
cd gitrecon
task install        # uv sync + npm install (hooks, bos)
task test
uv run gitrecon --help
```

## Credentials

| Variable | For | Without it |
| --- | --- | --- |
| `GITHUB_TOKEN` / `GH_TOKEN` | GitHub API | `gh auth token`, else 60 requests/hour |
| `GITHUB_TOKEN__<OWNER>` | GitHub API, only for requests about that owner (below) | the general token |
| `HF_TOKEN` | pushing the map | read-only, slower downloads |
| `OLLAMA_HOST`, `OLLAMA_MODEL` | `digest` | `localhost:11434`, `llama3` |
| `XAI_API_KEY`, `XAI_MODEL` | `posts` | `posts` refuses to run |

### A token per owner

An organization can refuse classic tokens, and a fine-grained token covers one owner only. Give
such an owner a token of its own, beside the general one:

```sh
GITHUB_TOKEN__THE_APOKRYF=github_pat_...    # The-Apokryf: upper case, "-" written as "_"
```

Make it on GitHub (*Settings → Developer settings → Fine-grained tokens*) with the organization as
*resource owner* and read-only *Metadata* and *Contents*. It is sent only to the GitHub API and only
in requests about that owner; refused, it is set aside with one warning and the general token serves.
`gitrecon status` lists whose tokens are set, never the tokens. A listing may then include the
organization's private repositories, if the token was given access to them.

Variables can also come from dotenv files, read in this order without overriding what
is already set: `GITRECON_ENV_FILE`, the project's `.env`, then `__WORKSHOP/forge/.env`
(a temporary home for workshop secrets).

## Where things go

| Path | What | Override |
| --- | --- | --- |
| `data/` | [[raw-buffer]], feed state, catalogs, digests, post drafts | `GITRECON_DATA` |
| `datasets/imperialmap/` | local copy of the [[atlas]] | `GITRECON_DATASETS` |

Both are git-ignored.

> **Remember!** Output saved with `--save` goes to `data/` (network diagrams to `data/networks/`,
> collected records to `data/raw/`, catalogs to `data/catalog/`), wherever you run the command
> from. Clones are the exception: they go to the forge, `~/__WORKSHOP/forge/<user or org>/`.

## In a container

No local Python needed - only Docker with Compose:

```sh
task docker:build
task docker:run -- stars sarverott        # any gitrecon command
task docker:listen -- org:github          # keep listening in the background (restarts with Docker)
task docker:stop
task docker:run -- menu                  # the interactive menu (commands and status)
```

- The image is Python on Debian slim with git, `resources/` and the locked core dependencies
  plus the `hub` extra (about 380 MB). Other extras: `docker build --build-arg EXTRAS="--all-extras" .`
  (Debian rather than Alpine because the `llm` extra's chromadb has no Alpine build.)

## Extras

| Extra | Brings | For |
| --- | --- | --- |
| (core) | requests, rich, lark, pyyaml, bs4, markdownify, marko, defusedxml, networkx, docker, podman | everything gitrecon does today except the two below |
| `hub` | huggingface-hub | `gitrecon atlas pull` / `push` |
| `llm` | chromadb, langchain, litellm, nanobot, ollama, openai | language models: digests, later CaptorLex |
| `net` | paramiko, scapy | network reconnaissance |
| `code` | tree-sitter, tree-sitter-language-pack | `gitrecon analyze --deep` (CaptorLex) |
| `translate` | argostranslate (brings torch, about 5 GB with its CUDA libraries) | `gitrecon translate` |
| `math` | sympy | `gitrecon.text.mathtext`: formulas in LaTeX as SymPy expressions |
| `all` | every extra above | |

`task install` runs `uv sync --all-extras`; a lighter install is `uv sync --extra hub`.
- `./data` and `./datasets` are mounted, so the [[raw-buffer]] and the [[atlas]] stay on the host,
  written as your user.
- Tokens (`GITHUB_TOKEN`/`GH_TOKEN`, `HF_TOKEN`) come from the environment; the `docker:*` tasks
  load them from `.env` and the forge `.env`. The container never calls `gh`.
- Without Task: `docker compose run --rm gitrecon stars sarverott`.
