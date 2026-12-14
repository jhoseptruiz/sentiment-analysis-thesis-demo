# Chilean Market News Sentiment Platform (thesis demo)

> **Demo repository.** This is a trimmed, runnable version of our undergraduate thesis
> project. The trained models, the full labeled corpus and the thesis report are not included.
> The app runs on a frozen snapshot of public data (up to 19 Nov 2026) with out-of-sample
> predictions already computed, so no model has to run live.

A web platform that reads Spanish-language financial news about the 31 issuers of the MSCI IPSA
(Chile's main stock index), classifies each headline's sentiment with a fine-tuned BERT model,
and combines that sentiment with a technical indicator into an informational signal per stock.

**Thesis:** *Plataforma Web Integrada de Información Financiera con Análisis de Sentimiento de
Noticias en Español para el Mercado Chileno*. Computer Engineering (Ingeniería Civil Informática),
Universidad del Bío-Bío, 2026.

## Screenshots

Design mockups from the thesis (the running prototype follows them):

| Home dashboard | News | Issuer detail |
|---|---|---|
| ![Home](docs/mockups/inicio.png) | ![News](docs/mockups/noticias.png) | ![Issuer](docs/mockups/ficha.png) |

<!-- TODO: replace with screenshots of the running app: docs/screenshots/home.png, news.png, relationships.png -->

## What it does

- **Live-style dashboard:** price chart with news markers per trading day, watchlist, sentiment
  signal with its components and weights, and reference assets (IPSA ETF, S&P 500, USD/CLP, copper).
- **News feed:** every headline linked to the issuers it mentions, with sentiment, model
  confidence and an impact estimate. Filters by sentiment, sector and text.
- **Relationship map:** suppliers, customers, competitors and owners of each company, extracted
  from headlines with an LLM, plus 250-day return correlations.
- **Customizable layout:** drag, resize and add widgets; the layout is saved per user in PostgreSQL.
- **Plan-based access control** enforced on the server, light and dark themes.

## Results

Sentiment classifier, 4 classes (not relevant, negative, neutral, positive), temporal train/test
split on 12,085 headlines:

| Model | Macro-F1 (test, n = 2,122) | Macro-F1 vs. human labels | Cohen's kappa vs. humans |
|---|---|---|---|
| TF-IDF + logistic regression | 0.664 | 0.688 | 0.53 |
| BETO (Spanish BERT) | 0.746 | 0.728 | 0.58 |
| FinBERT multilingual | 0.763 | 0.750 | 0.60 |
| **BETO + FinancES pre-training** | **0.777** | **0.787** | **0.65** |

Event study on 2025–2026 data: on days with news, stocks the model tagged positive beat the
other issuers by **+32.9 bps** more than those tagged negative (t = 2.34). As a forward-looking
trading signal on its own, sentiment showed no significant predictive power, and the write-ups
say so. The full numbers are in [`sentimiento/resultados_senal_v2_limpio.md`](sentimiento/resultados_senal_v2_limpio.md).

## Stack

| Layer | Technology |
|---|---|
| NLP | PyTorch, Hugging Face Transformers (BETO, FinBERT), scikit-learn |
| API | Python, FastAPI, psycopg 3, pandas |
| Database | PostgreSQL 16 |
| Frontend | React 18, TypeScript, Vite, TradingView Lightweight Charts, react-grid-layout |
| DevOps | Docker (multi-stage build), Docker Compose, GitHub Actions |

## Run it

Requires Docker.

```bash
cd prototipo
docker compose up --build
```

Open <http://localhost:8000>. The interactive API docs are at <http://localhost:8000/api/docs>.
The first start takes a few minutes while it builds the UI and loads the database.
There is no login: every request acts as the demo user on the top plan.

### Tests

```bash
cd prototipo/backend
pip install -r requirements.txt pytest httpx
DATABASE_URL=postgresql://plataforma:plataforma@127.0.0.1:55432/plataforma python -m pytest
```

CI runs the API tests against a fresh PostgreSQL with the demo data, type-checks and builds the
frontend, and builds the Docker image.

## Repository layout

```
prototipo/        the running app
  backend/        FastAPI REST API, signal and impact calculation, issuer alias matching
  frontend/       React + TypeScript UI
  db/             schema generated from the thesis data model, and the demo data snapshot
  carga/          loaders used to build the snapshot (prices, news, LLM-extracted relationships)
sentimiento/      training, evaluation and signal back-test scripts, with their saved results
pruebas_senal/    first signal back-test and its output
etiquetado/       labeling guidelines and label-quality scripts
docs/mockups/     UI mockups from the thesis
```

The training scripts are included to show the method. They expect the labeled corpus and the
model checkpoints, which are not part of this demo.

## What I learned

- Building a labeled dataset is most of the work: guidelines, calibration rounds, and measuring
  agreement against a human sample before trusting any metric.
- Temporal splits and out-of-sample predictions matter for financial data; a random split
  inflates results.
- Being honest about a negative result (sentiment alone did not predict returns) is part of the
  deliverable, and the platform labels its signal as information, not investment advice.

## Authors

Milencka Arriagada and Jhosept Ruiz. Thesis supervised at Universidad del Bío-Bío.

Data: prices from Yahoo Finance, headlines from Google News, indicators from mindicador.cl.
Charts by TradingView Lightweight Charts (Apache 2.0).
