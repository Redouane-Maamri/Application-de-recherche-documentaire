# Contributing to DocuMind AI

This project is developed by two people. Every change goes through a branch, a pull request and a
review by the other member, so that the history shows who did what.

## Rules

- **Never commit directly to `main`.** Branch → pull request → review → merge.
- **Small, regular commits** with a message that says what was done (not "update" or "fix").
  Commit every day you work; do not group everything at the end.
- **Every pull request is reviewed by the other member** before merging: read the code, ask
  questions, approve only what you understand.
- **CI must be green** (lint, types, tests, Docker build) before merging.
- **Never commit** personal documents, `.venv/`, `chroma_db/`, `logs/`, `models/*.joblib` or secrets.
  Training documents must be public, with their source and licence in `data/training/labels.csv`.
- **No force-push** on shared branches.
- Each member writes in the weekly report (fiche de suivi) what they did; it must match their commits
  and pull requests.

## First-time setup

```bash
git clone https://github.com/Redouane-Maamri/Application-de-recherche-documentaire.git
cd Application-de-recherche-documentaire
python3.11 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
ollama pull qwen2.5:3b && ollama pull nomic-embed-text
python -m src.classifier.train
```

Use the e-mail address of your GitHub account, otherwise your commits are not linked to your profile:

```bash
git config user.name "Your Name"
git config user.email "the-email-of-your-github-account@example.com"
```

## Workflow for each task

```bash
git checkout main && git pull                 # start from the latest main
git checkout -b feat/short-task-name          # one branch per task
# ... work ...
ruff check . && mypy && python -m pytest      # same checks as CI
git add -A && git commit -m "feat(scope): what was done"
git push -u origin feat/short-task-name
```

Then on GitHub: **Compare & pull request** → describe the change and how it was tested →
**Reviewers**: the other member. After approval and green CI: **Merge**, then delete the branch.

Branch prefixes: `feat/` (feature), `fix/` (bug), `docs/` (documentation, report), `data/` (dataset),
`test/` (tests only).

## Remaining tasks

| # | Task | Owner | Branch | Done when |
|---|---|---|---|---|
| 1 | Review the open pull requests (eval harness → UI), with real comments | Mouad | — | Each PR approved or changes requested |
| 2 | Classifier dataset: **first part done** (38 documents, 5 types, held-out set 8/8, branch `feat/classifier-dataset`). Follow-up: add 2–4 varied public PDFs to **business** and **administrative** (company reports, French forms), with source + licence, through the `/classifier` page, then retrain | Mouad | `data/classifier-dataset-2` | Report regenerated; per-class F1 for business and administrative does not drop |
| 3 | Clean-machine test: clone, `docker compose up --build`, follow the README; fix unclear steps, add a "Troubleshooting" section | Mouad | `docs/install-check` | App reachable on a machine that never ran the project |
| 4 | Extend the evaluation: 10 harder questions and a document containing a hidden instruction (prompt-injection test); re-run and commit the results | Mouad | `feat/eval-extension` | New results in `results/eval/`, injection resisted or failure analysed |
| 5 | FastAPI `/ask` and `/documents` endpoints with tests (task T8 of the launch file) | Mouad | `feat/api` | Endpoints tested in CI, documented in the README |
| 6 | Written report (6 pages max, in the repository): problem, architecture, choices vs alternatives, measured results, limits | Both | `docs/report` | PDF/Markdown in `docs/`, each section reviewed by the other member |
| 7 | Weekly reports (weeks 2 and 3) and slides | Both | `docs/report` | In the repository 48 h before the defence |
| 8 | Rehearse the defence: live demo on the Docker app, each member answers questions alone | Both | — | Demo run end to end at least once |

Useful commands for the evaluation and the classifier are in the [README](README.md#evaluation-methodology).
