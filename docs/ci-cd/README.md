# CI and CD

[Etaxfiler payroll pipeline](../../README.md) › [Docs](../README.md) › **CI and CD**

## CI — `.github/workflows/ci.yaml`

One job, **Checks**, on Ubuntu, in about a minute:

```text
checkout ─▶ install uv ─▶ uv sync --locked ─▶ ruff format --check ─▶ ruff check ─▶ mypy ─▶ pytest + coverage ≥ 80%
```

| When it runs | Why |
| --- | --- |
| A pull request (every push to a work branch) | Work branches are tested on the PR only, so each push runs once |
| A push to `master` or a line `v*.*.x` | The merged result is checked again |
| By hand (`workflow_dispatch`) | A re-run without a new commit |

- Actions are pinned by commit SHA (checkout v7.0.1, setup-uv v10.4.2, checked 2026-12-12).
- `uv sync --locked` fails if `uv.lock` is out of date, so CI uses exactly the locked versions.
- It is a plain workflow, lighter than the CI standard I use on my own projects (D-0005).

## CD

None: nothing is deployed. Running it on a server is described in
[infra/00-deployment-runbook.md](../../infra/00-deployment-runbook.md) (D-0007).
