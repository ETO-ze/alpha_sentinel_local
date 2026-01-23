# Alpha Sentinel Local Deployment

This repository contains the key pieces of a local deployment of **Alpha Sentinel**, a Binance/Web3 monitoring system.  It is designed to run on a single machine via Docker Compose and includes a FastAPI control plane and an optional Streamlit UI.

## Completed Features

- **Local deployment via Docker Compose** – the included `docker‑compose.yml` and `docker‑compose.override.yml` run the FastAPI API server and (optionally) the Streamlit UI.  The `./app` directory in the API container is bind‑mounted so that code changes persist across `docker compose up` rebuilds.
- **TokenList watcher (P3.0)** – the API watcher can fetch a token list, detect additions/removals/field changes and write corresponding alerts to the SQLite database.  The `/control/sources/tokenlist/refresh` endpoint can trigger a manual refresh.
- **Control plane endpoints** – health checks, push/mute controls, translation toggles and the ability to update on‑chain settings are exposed via `/control/*` routes.  The state of each watcher can be queried at `/control/sources/status`.
- **Streamlit UI** – a simple dashboard (`streamlit_app.py`) shows the latest symbol statistics and alerts, allows push/mute and translation settings to be toggled, and can trigger manual token list refreshes.
- **15‑second and Binance candle charts** – the UI plots internal 15‑second price/volume charts for monitored symbols and can fetch candlestick (OHLC) data from Binance.  A separate toggle allows the Binance chart to auto‑refresh without interfering with the rest of the app.
- **Sources status page** – the UI includes a tab that exposes the raw JSON returned by `/control/sources/status` for debugging.

## Incomplete / Future Work

- **On‑chain BSC watcher (P3.2) alerts** – although the watcher can build a BSC watchlist and scan for `Transfer` events, producing USD‑denominated alerts is not fully verified.  Price feeds and decimals must be confirmed, and sensible `min_usd` thresholds need to be established to avoid spamming.
- **Persistent on‑chain scanning** – by default the sample override disables the on‑chain watcher to simplify local testing.  To enable scanning, set `ONCHAIN_ENABLED=1` in your environment and adjust `watchlist_top_n`, `scan_blocks` and related parameters via the `/control/sources/onchain` endpoint.
- **Comprehensive alert viewing** – the API writes alerts to a SQLite database, but only the latest few alerts appear in the current UI.  A more complete alert history or filtering interface is left for later development.
- **Sensitive configuration files** – the UI uses a `config.yaml` file for certain settings (e.g. API keys).  This file is intentionally **excluded** from the repository; users should create their own version with the necessary credentials.
- **Production deployment and CI** – container images are built locally and may fail to pull base images if Docker Hub is blocked.  A proper build pipeline and pre‑cached base images should be set up for production use.

## Repository Layout

- `docker‑compose.yml` – base Compose definition for the API and UI containers.
- `docker‑compose.override.yml` – sample override that bind‑mounts `./app` into the API container and `./ui` into the UI container.  It also disables the BSC on‑chain watcher by default (`ONCHAIN_ENABLED=0`).  Adjust these environment variables as needed.
- `streamlit_app.py` – the Streamlit application providing the dashboard, controls, charts and status pages.
- `alpha_sentinel_patch_pack_v4.zip` – a patch bundle containing updated FastAPI components (`app/engine.py`, `app/control.py` and `app/main.py`) used to restore `/control/sources/*` routes in existing deployments.
- `app/` – the directory from the patch pack containing patched API code.  When using the supplied override, this directory will be mounted into the API container at runtime.

## Getting Started

1. Clone this repository and extract the patch files:

   ```bash
   git clone <your‑fork‑url>
   cd <repo>
   unzip alpha_sentinel_patch_pack_v4.zip
   # The patched files will extract into the `app/` directory
   ```

2. Review `docker‑compose.override.yml` and set any environment variables you need (e.g. `ONCHAIN_ENABLED=1` to enable on‑chain scanning).

3. Start the services:

   ```bash
   docker compose up -d --build
   ```

4. Visit the API at `http://localhost:8000` (see `/docs` for Swagger UI) and the dashboard at `http://localhost:8501`.

## Notes on Sensitive Data

This repository **does not** include any credentials, SQLite databases or other sensitive runtime data.  In particular, files such as `config.yaml` or the `data/` directory should be created privately by the operator and must not be committed.
