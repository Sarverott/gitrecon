# Tutorials

Commands are written as `gitrecon`. In a fresh clone, write `uv run gitrecon`.

## 1. What is this repository made of?

```sh
gitrecon analyze PATH
gitrecon imports PATH
gitrecon relations PATH
```

The first counts languages and finds frameworks, the second shows which file uses which, the third what the repository depends on. Longer: [analysing code](https://gitrecon.readthedocs.io/en/latest/guides/analysing-code/).

## 2. See its history, and hear it

```sh
gitrecon gitgraph PATH --format mermaid
gitrecon score PATH --format midi
```

The first draws all branches as a diagram, the second turns commits into notes: every branch is a string of a guitar.

## 3. Who is connected to whom?

```sh
gitrecon network octocat --format mermaid
```

It draws the owners around a user, and who forks from whom. Without a token this can use up the hour's requests.

## 4. Collect events and draw conclusions

```sh
gitrecon events org:github
gitrecon map
gitrecon label
```

Events are stored first and never changed. The map and the labels are made from them again each time. Longer: [collecting activity](https://gitrecon.readthedocs.io/en/latest/guides/collecting-activity/).

## 5. Without remembering commands

```sh
gitrecon menu
```

The menu asks for everything and shows the command before it runs. Longer: [the menu](https://gitrecon.readthedocs.io/en/latest/guides/menu/).

## Data for programs

Most commands take `--json` for data and `--urls` for a list of addresses. Longer: [integration](https://gitrecon.readthedocs.io/en/latest/guides/integration/).
