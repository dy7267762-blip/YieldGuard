# YieldGuard

> UsefulBI Engineering Challenge 2027 · UBI-EC27-27 · [@dy7267762-blip](https://github.com/dy7267762-blip)

## 1. Overview
Process engineers need to narrow hundreds of readings to a manageable set of possible explanations for low semiconductor yield. YieldGuard profiles the SECOM data, ranks differences between passing and failing lots and prepares an editable eight-discipline (8D) investigation. A quality manager decides whether to close it.

On the full public snapshot, 1,463 of 1,567 lots passed (93.36%). The workflow profiles all 590 sensors and ranks 446. Success means repeatable screening, cited guidance and an audit record for every approval. No improvement in factory yield or staff time is claimed.

![Yield overview](docs/screenshots/overview.png)

## 2. Architecture
![Three tiers and delivery](docs/diagrams/architecture.png)

| Tier | Implementation | Location |
| --- | --- | --- |
| Presentation | React, TypeScript, Vite, Recharts, Nginx with local HTTPS | [frontend](frontend) |
| Application | FastAPI, Pydantic, psycopg, PostgreSQL 16 | [backend](backend), [schema](infra/database/init.sql) |
| Data and AI | pandas, Parquet, Ollama, pgvector, LangChain tools | [pipelines](pipelines), [ai](ai) |
| Delivery | Compose, GitHub Actions, pytest, Ruff and ESLint | [Compose](docker-compose.yml), [workflow](.github/workflows/ci.yml) |

See the [architecture decisions](docs/adr), [deployment](docs/diagrams/deployment.png), [data flow](docs/diagrams/flow.png), [entity relationships](docs/diagrams/er.png) and [interaction sequences](docs/sequences.md).

## 3. Features
- [x] FR-M01 Pair each raw reading row with its label and timestamp.
- [x] FR-M02 Inspect missingness, constants, outliers and five stored quality checks.
- [x] FR-M03 Publish deterministic feature rankings.
- [x] FR-M04 Browse daily yield, lot counts and searchable profiles.
- [x] FR-M05 Ask questions with citations to the procedure, FMEA, containment guidance and Gold records.
- [x] FR-M06 Generate D1–D8, inspect tool calls and edit the draft.
- [x] FR-M07 Submit for manager approval, return for revision or close with an audit trail.

## 4. Dataset

| Source | License | Retrieved | Volume |
| --- | --- | --- | --- |
| McCann & Johnston (2008), [SECOM](https://doi.org/10.24432/C54305), [UCI](https://archive.ics.uci.edu/dataset/179/secom) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 31 Dec 2026 | 1,567 lots, 590 measurements per lot, 104 failures |

[Ingestion](pipelines/ingest.py) checks the archive digest, then preserves both raw files. See the [five-row sample](pipelines/sample). Each observation represents a lot. Pair by row order because some timestamps repeat. Sensor IDs start at S001. Labels −1 and +1 indicate pass and fail. The Silver layer contains 924,530 long-form readings with missing flags. Gold yields and scores go to Parquet and PostgreSQL. Derived data uses anonymous IDs throughout.

## 5. Prerequisites
- Git, Python 3 for local credential generation, Docker with Compose v2 or later and a running Docker engine.
- Ollama on the host. Start the application or run `ollama serve` once. Keep it running.
- Internet for the first image, dataset and model downloads. No paid account is required.

```sh
ollama pull qwen2.5:1.5b
ollama pull all-minilm
```

## 6. Configuration

From the repository root run `python3 infra/configure.py` once. It copies [.env.example](.env.example) to a private .env and fills in randomly generated secrets. It refuses to overwrite an existing file. Keep the file and all passwords local.

| Variable | Purpose |
| --- | --- |
| POSTGRES_PASSWORD, JWT_SECRET | Database password and API signing key |
| ENGINEER_PASSWORD, MANAGER_PASSWORD | Local demo passwords for usernames **engineer** and **manager** |
| LLM_MODEL, EMBED_MODEL, OLLAMA_URL | Local model names and the host endpoint reachable from Docker |
| VITE_API_URL, WEB_PORT | API path at build time and host HTTPS port |

## 7. Run locally

```sh
docker compose up -d --build
docker compose ps -a
docker compose logs pipeline
```

Open [YieldGuard](https://localhost:8443). Nginx generates a self-signed localhost certificate at startup. Expect a browser trust warning for this local demo. Check [API health](http://localhost:8000/health) and [Swagger](http://localhost:8000/docs). A successful pipeline exits with code 0. The other three services stay up. The first AI call indexes the documents and may take longer while Ollama loads.

1. Sign in as **engineer** with the corresponding password from .env. Check the daily trend, the missing-data warning and the first ranked sensor.
2. Open **Feature rankings**, choose **Investigate** for S060 and open an investigation. Generate a draft and expand the trace. Ask “What belongs in D3 containment?” and inspect the citation.
3. Review each section, record the actual responsible team and submit. An engineer has no approval action.
4. Sign out and sign in as **manager**. Under **Approval**, inspect the pending case. Reject with a reason to request changes, or approve to archive the report. Closed reports remain in **8D workspace**.

```sh
# Repeat the full snapshot and compare the logged checksum
docker compose run --rm pipeline
# Optional date or lot selection replaces the entire current analytical snapshot
docker compose run --rm pipeline python -m pipelines.run_pipeline --start 2008-08-01 --end 2008-08-31
# Restore the full sample before evaluation
docker compose run --rm pipeline
docker compose down
```

Use `--lot 1 3 7` for selected row IDs. Small scopes may have no rankable features. Saved investigations retain their evidence. Keep the database volume when stopping the stack.

## 8. Tests and CI

With the stack running, use the commands below. The integration fixtures isolate their test schemas. API tests simulate model calls. The evaluation and browser checks use the real local models.

```sh
docker compose run --rm --no-deps backend pytest tests/test_api.py --cov=backend --cov-fail-under=60
docker compose exec -T backend python -m ai.evaluate
python3.11 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt -r pipelines/requirements.txt
.venv/bin/pytest -q tests/test_pipeline.py
.venv/bin/ruff check .
(cd frontend && npm ci && npm run lint && npm run build)
```

For the optional browser reproduction, use Node 24 and installed Chrome. This creates and approves a simulated case and refreshes screenshots.

```sh
npm install --prefix .local/browser playwright
NODE_PATH="$PWD/.local/browser/node_modules" node --env-file=.env tests/browser.cjs
```

[GitHub Actions](https://github.com/dy7267762-blip/YieldGuard/actions) checks every push and pull request, builds the Docker images, compares two full pipeline runs, runs the API tests and checks the proxy. [Local evidence](docs/evidence) includes 8 pipeline tests, 5 API tests with 97% backend line coverage, matching checksums, and Chrome timings.

## 9. Deployment

The supported deployment is local. From a fresh clone, complete sections 5–7. A separate checkout with a fresh database and data download on a 16 GB Mac reached the proxied health endpoint in 30 seconds with cached images and a 4 GB Docker VM. The test used alternate ports to keep the main app running. Model downloads were excluded. A physical 8 GB laptop remains unverified.

If AI calls fail, confirm both models with `ollama list` and check the host endpoint from the backend network. On Linux, make the host service reachable only from the trusted Docker network. If the app has a stale API address after recreating only the backend, restart the frontend. Review `docker compose logs backend pipeline` for request IDs and check results.

## 10. RAG evaluation

| Metric | Local result |
| --- | --- |
| Questions | 15, including 3 unsupported |
| Retrieval hit rate @3 | 12/12 answerable |
| Answer checks | 15/15 |
| Unsupported questions declined | 3/3 |

[Detailed results](docs/evidence/rag.json) use the full snapshot. Expected sources and key phrases check extractive answers. Gold lookups return the top three database rows. Unsupported answers must decline with no citations. This small development set was used to refine the D1 text. Its scores do not estimate performance on unseen questions.

## 11. Screenshots

[Sign in](docs/screenshots/login.png) · [Rankings](docs/screenshots/features.png) · [8D workspace](docs/screenshots/workspace.png) · [Approval](docs/screenshots/approval.png) · [Mobile dashboard](docs/screenshots/mobile.png) · [Mobile rankings](docs/screenshots/mobile-features.png)

## 12. Acknowledgements and AI assistance

UCI provided the attributed SECOM data above. Local inference uses [Ollama](https://ollama.com/) with Qwen2.5 and all-minilm. The UI uses Lucide icons and Inter. OpenAI Codex assisted with requirements analysis, implementation, knowledge drafts, tests, debugging, diagrams and submission materials. Review the generated code, procedures, evidence and model limitations before using or presenting the system.

## 13. Known limitations

Anonymized measurements support hypotheses only. The system cannot identify physical equipment or verify factory actions. All decisions are simulations. The single active analytical snapshot is intended for one local reviewer workflow. Shared demo accounts, a local certificate and synchronous model calls are unsuitable for production. Rankings omit constant, highly incomplete and insufficiently observed signals. Failure prediction, alerting and cloud deployment are outside scope.
