# Contributing to KnowledgeMesh

Thanks for helping out! Bug reports, docs fixes, tests and features are all welcome. This guide
covers how to get set up, what to check before opening a pull request, and how changes get
merged.

## Ways to help

- **Report a bug or suggest a feature:** open an issue using one of the forms.
- **Pick up an issue:** issues labelled `good first issue` are small and well scoped. Comment on
  the issue first so two people don't work on the same thing.
- **Improve docs:** if a setup step tripped you up, that's a bug in the docs. Fix it or tell us.

For anything larger than a small fix, please open an issue to discuss the approach before you
start, so your time isn't spent on something that can't be merged.

## Get it running

Follow [`docs/how-to-run.md`](docs/how-to-run.md) to start the full stack with Docker Compose.
It ends with an upload → question → cited answer check, and has a troubleshooting section for
common setup problems.

To find your way around the code, see [`docs/architecture.md`](docs/architecture.md) and
[`docs/repository-structure.md`](docs/repository-structure.md).

## Workflow

1. Fork the repository and clone your fork.
2. Create a branch from `main` named after the change, e.g. `fix/register-error-message` or
   `feat/ollama-embeddings`.
3. Make the change, with tests where it makes sense.
4. Run the checks below for the parts you touched.
5. Push to your fork and open a pull request against `main`.

Keep each pull request to one logical change. Small PRs get reviewed and merged much faster.

## Checks before opening a pull request

### Python services (`services/<name>/`)

Each service is a FastAPI app with Python 3.12. Run its tests and lint from the service folder:

```bash
cd services/worker-service
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
PYTHONPATH=../.. python -m pytest  # Windows PowerShell: $env:PYTHONPATH="../.."; python -m pytest
ruff check app tests
ruff format app tests
```

`PYTHONPATH=../..` makes the shared `shared/` package importable, as it is in the Docker images.

Not every service has tests or a `requirements-dev.txt` yet. Adding them is a great first
contribution. New code should come with tests in `services/<name>/tests/`.

### Frontend (`frontend/`)

```bash
cd frontend
npm ci
npm run lint
npx tsc --noEmit
npm run build
```

### Full stack

If your change affects how services talk to each other, also rebuild and try the real flow:

```bash
docker compose up --build -d --wait
```

## Commit messages

We use [Conventional Commits](https://www.conventionalcommits.org/):

```
type(scope): short imperative summary
```

- **Types:** `feat`, `fix`, `docs`, `test`, `refactor`, `perf`, `build`, `ci`, `chore`
- **Scopes:** `auth`, `gateway`, `ingestion`, `worker`, `retrieval`, `llm`, `frontend`, `infra`,
  `docs`, `ci`
- Keep the summary under 72 characters. In the body, explain **what** changed and **why**.

Example: `fix(worker): keep ingestion loop alive on redis timeouts`

## Pull requests

In the PR description, include:

- what the change does and why,
- how you tested it (commands you ran, or steps in the UI),
- screenshots for UI changes,
- the issue it closes, e.g. `Closes #12`.

A maintainer will review your PR and may ask for changes. That's a normal part of the process,
not a rejection.

## Ground rules

- **Never commit secrets.** `.env` is git-ignored; only `.env.example` (with empty values) is
  committed. If you accidentally push a key, revoke it immediately.
- **Report security problems privately.** See [`SECURITY.md`](SECURITY.md); don't open a public
  issue.
- Be respectful. This project follows our [Code of Conduct](CODE_OF_CONDUCT.md).

## License

By contributing, you agree that your contributions are licensed under the project's
[MIT License](LICENSE).
