# SentinelPR demo

This repository shows [SentinelPR](https://github.com/PiyushShips/sentinel-pr), an AI agent that reviews pull requests. Open the **Pull requests** tab to see its comments.

The code here is `splitapp`, a small app for sharing the costs of a trip. The app and its pull requests were made for this demo.

## What happens on a pull request

1. Opening or updating a pull request starts the agent.
2. It reads the title, the description and the changed lines. It never runs the code.
3. It comments on the lines where it sees a problem. If it suggests code, a person with write access can commit it with one click. Suggestions are not tested.
4. It writes one summary, and edits it after each update.

The agent can only comment. A person decides what to change and merge. It can miss problems, and it can be wrong.

## When there is no review

- The pull request is a draft, or comes from a fork.
- It has a merge conflict. GitHub starts the agent only after the conflict is solved.
- It changes more than 500 lines. The summary then says that the review failed.

## Run the app and its tests

You need [uv](https://docs.astral.sh/uv/).

```bash
uv run --no-project --python 3.13 python -m splitapp.cli --help
uv run --no-project --python 3.13 --with "pytest>=9,<10" python -m pytest
```

## See one month

`month Goa 2026-01-15` shows the spending of January 2026. Without a date it shows the current month.

The report has the same totals by category as `spending`.
