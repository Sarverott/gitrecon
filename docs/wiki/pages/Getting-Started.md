# Getting started

## 1. Install

You need [uv](https://docs.astral.sh/uv/), [Task](https://taskfile.dev) and Node.js 22.18 or newer.

```sh
git clone https://github.com/Sarverott/gitrecon.git
cd gitrecon
task install
```

Only Docker at hand? Run `task docker:build`, then `task docker:run -- menu`.

## 2. Ask something

This works at once and needs no account. It tells what the repository you are in is made of:

```sh
uv run gitrecon analyze
```

## 3. Give it a token

Without a token GitHub allows 60 requests an hour. If you use the GitHub command line, `gh auth login` is enough. Otherwise put a token into `GITHUB_TOKEN`.

```sh
uv run gitrecon status
```

## 4. Know where things go

Everything collected goes to the folder `data/`, and the local copy of the map to `datasets/`. Nothing is published by itself.

## Next

Try the [tutorials](Tutorials), or read the full [installation guide](https://gitrecon.readthedocs.io/en/latest/guides/installation/).
