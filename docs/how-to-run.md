# How to run KnowledgeMesh

This guide takes you from a fresh clone to a cited answer in your browser. Expect about
15 minutes the first time, most of it spent building images.

## Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (includes Docker Compose v2),
  running. The first build compiles seven images, so give Docker a few GB of RAM.
- An **OpenAI API key** with a little credit. Today the key is needed for embeddings
  (indexing and search) even if you use Ollama for chat. A local-only setup is planned.

## 1. Create `.env`

From the **repo root** (where `docker-compose.yml` lives):

```bash
cp .env.example .env
```

On Windows PowerShell: `Copy-Item .env.example .env`

Then open `.env` and fill in these values:

| Variable | What to put |
|---|---|
| `POSTGRES_USER` | Any name, e.g. `knowledgemesh` |
| `POSTGRES_PASSWORD` | A random string (see below) |
| `POSTGRES_DB` | Any name, e.g. `knowledgemesh` |
| `JWT_SECRET` | A different random string (see below) |
| `OPENAI_API_KEY` | Your key, pasted exactly, with no quotes or spaces |

Generate a random string with any of these:

```bash
openssl rand -hex 32
python -c "import secrets; print(secrets.token_hex(32))"
```

Windows PowerShell:

```powershell
$b = New-Object byte[] 32; [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b); ($b | ForEach-Object { $_.ToString('x2') }) -join ''
```

Everything else in `.env.example` has a working default. `.env` is git-ignored: never commit it.

> **Tip:** give your key a monthly spend limit in the OpenAI dashboard. Testing locally costs
> cents, and a cap makes a leaked or looping key harmless.

## 2. Build and start

```bash
docker compose up --build -d --wait
```

`--wait` returns once every service passes its health check. Compose starts Postgres and Redis
first, then the FastAPI services, then the gateway, frontend and NGINX, so the first page load
doesn't hit a cold 502.

Check that all 10 services report `healthy`:

```bash
docker compose ps
```

## 3. Try the full flow

1. Open **http://localhost:8080** (or the `HTTP_PORT` you set) and click **Get started**.
2. Register with any address on a normal-looking domain, e.g. `you@example.com`. Reserved
   domains such as `.test` or `.local` are rejected.
3. Go to **Documents → Upload** and pick a PDF, Markdown or text file. Its status goes from
   **queued** to **indexed**, usually within a few seconds (click **Refresh**).
4. Go to **Query** and ask something the document answers. You should get an answer, with the
   passages it used listed under **Sources**.

If any step fails, see [Troubleshooting](#troubleshooting).

## Ports (defaults)

| Port | Service        | Notes                          |
|------|----------------|--------------------------------|
| 8080 | NGINX          | **Primary URL** for the app    |
| 8000 | Gateway        | Direct API (same paths as `/api` without prefix) |
| 8001 | Auth           |                                |
| 8002 | Ingestion      |                                |
| 8003 | Retrieval      |                                |
| 8004 | LLM            |                                |
| 8005 | Worker         |                                |
| 3000 | Next.js        | Direct frontend (bypass NGINX) |
| 5432 | Postgres       |                                |
| 6379 | Redis          |                                |

Override with the `*_PORT` variables in `.env`. If one is already taken (another project's
Postgres on 5432, for example), change it there.

## Optional: Ollama as chat backend

1. Start the sidecar: `docker compose --profile ollama up -d ollama`
2. Pull a model inside the container (example): `docker compose exec ollama ollama pull llama3.2`
3. Set **`LLM_PROVIDER=ollama`**, **`OLLAMA_BASE_URL`** (Compose default targets **`http://ollama:11434`** from **llm-service**), and **`OLLAMA_MODEL`** to match the pull. **OpenAI** is still required for **embeddings** and **query vectors** unless you change ingestion/retrieval separately.

## Stop and reset

- **Stop:** `docker compose down` (your data stays in Docker volumes)
- **Stop and wipe the database and uploads:** `docker compose down -v`. This deletes all
  accounts, workspaces and documents, and can't be undone.

## Troubleshooting

Start with the logs of the service that failed:

```bash
docker compose logs <service> --tail 100
```

### `password authentication failed for user "..."` (auth exits with code 3)

The Postgres volume was created by an earlier run with a different `POSTGRES_PASSWORD`.
Postgres only reads that variable the **first** time the volume is created, so changing `.env`
afterwards has no effect. Either put the old password back in `.env`, or wipe the volume (this
deletes all local data):

```bash
docker compose down -v
docker compose up -d --wait
```

### Query fails with `Connection error.` / `CERTIFICATE_VERIFY_FAILED`

Look for this in `docker compose logs llm-service` or `retrieval-service`:

```
[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: self-signed certificate in certificate chain
```

Something on your machine or network is intercepting HTTPS: antivirus "encrypted connection
scanning" (Kaspersky, Avast, ESET, Bitdefender…), a corporate proxy, or a VPN. Your OS trusts the
interceptor's certificate, but the Linux containers don't. To confirm, check who signed the
certificate the containers see:

```bash
docker compose exec retrieval-service python -c "import socket,ssl; c=ssl.create_default_context(); c.check_hostname=False; c.verify_mode=ssl.CERT_NONE; s=c.wrap_socket(socket.create_connection(('api.openai.com',443)),server_hostname='api.openai.com'); print(ssl.DER_cert_to_PEM_cert(s.getpeercert(True)))" | openssl x509 -noout -issuer
```

If the issuer isn't a public authority (such as Google Trust Services), add **`api.openai.com`**
to the exclusions of your antivirus's HTTPS / encrypted-connection scanning. Use a narrow
exclusion rather than turning scanning off. On a managed work machine, ask IT for the exclusion.
Using a corporate root certificate inside the containers isn't supported yet; please open an
issue if you need it.

Uploads may index fine and then queries fail, because some scanners only start intercepting a
domain after a few connections.

### Documents stay **queued**

1. Check that `OPENAI_API_KEY` is set in `.env`, then recreate the services:
   `docker compose up -d --wait`.
2. Check that the worker's queue loop is running. Its log should contain
   `ingestion worker listening on km:ingestion:jobs` and no `ingestion worker crashed`:

   ```bash
   docker compose logs worker-service | grep -E "ingestion worker"
   ```

3. Look for OpenAI errors in the same log: an invalid key, no credit, or the TLS problem above.

### Docker Desktop won't start: `dockerInference: The file cannot be accessed by the system`

A socket file left over from a crash blocks Docker's AI / Model Runner component (Windows).
Quit Docker Desktop, delete the file, and start Docker Desktop again:

```powershell
Remove-Item "$env:LOCALAPPDATA\Docker\run\dockerInference" -Force
```

If it comes back, turn off **Docker Model Runner** under **Settings → AI**. KnowledgeMesh
doesn't use it.

### The Docker engine stops during `docker compose up --build`

Building all images at once can exhaust Docker's memory, typically during the frontend's
`npm ci`. Build the frontend on its own, then the rest:

```bash
docker compose build frontend
docker compose up --build -d --wait
```

If it keeps happening, give Docker more memory: **Settings → Resources** on macOS, or `memory=`
in `%USERPROFILE%\.wslconfig` on Windows (WSL 2 backend).

### Register says "Something went wrong"

The form doesn't show the server's validation message yet. Usually the email domain is reserved
(`.test`, `.local`) or the password is shorter than 8 characters.

### Uploads fail with 413

NGINX allows **100m** on `/api/`; raise `client_max_body_size` in `infra/nginx/nginx.conf` if
you need larger files.

### `dependency failed to start`

Another service failed its health check first. Run `docker compose ps -a` to find which one
exited, then read its logs. It's usually a missing required `.env` value or one of the problems
above.

### Secrets ever committed to Git

Deleting them in the latest commit is not enough—use history rewriting (e.g.
`git filter-repo`), **rotate** every leaked credential, and **force-push** only after
coordinating with anyone who cloned the repo.

## Local frontend dev (without Docker for Next)

Create **`frontend/.env.local`** with `GATEWAY_INTERNAL_URL` pointing at your gateway, run `npm run dev` in `frontend/`, and keep backends running. Next.js rewrites **`/api/*`** to that URL (see [`architecture.md`](architecture.md)).
