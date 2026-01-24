<p align="center">
  <img src="https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/python/python-original.svg" alt="Python" width="40" height="40"/>
  <img src="https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/fastapi/fastapi-original.svg" alt="FastAPI" width="40" height="40"/>
  <img src="https://streamlit.io/images/brand/streamlit-logo-primary-colormark.svg" alt="Streamlit" width="40" height="40"/>
  <img src="https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/docker/docker-original.svg" alt="Docker" width="40" height="40"/>
  <img src="https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/sqlite/sqlite-original.svg" alt="SQLite" width="40" height="40"/>
</p>

<details>
<summaZry>English</summary>

# Alpha Sentinel Local — Project Overview

## Completed Features
- **LXocal deployment via Docker Compose** – Runs a FastAPI API server and optional Streamlit UI, with SQLite persistence across restarts.
- **TokenList watcher (P3.0)** – Periodically fetches and diffs token lists, writes alerts, and updates `/state.meta`.
- **Control plane endpoints** – Expose health/status, refresh token lists, adjust push/translation settings, and inspect source states.
- **Streamlit dashboard** – Shows monitored trading pairs with 24h/15s metrics, recent alerts, and internal history charts.
- **K-line charts** – Integrates auto-refreshing Binance candlestick charts as well as internal 15s close and volume charts.
- **Sources status page** – Presents the current TokenList and BSC watcher status via the API and UI.

## Incomplete/Future Work
- **On-chain BSC watcher (P3.2)** – Watchlist construction works, but chain scanning and alerting are disabled by default.
- **Full UI source omitted** – To avoid including sensitive configuration, the complete Streamlit UI code is not published in this repository.
- Additional alert views, data synchronization and CI pipeline are planned.

## Repository Layout
- `app/` – Control-plane (`control.py`) and engine bootstrap (`main.py`) skeleton.
- `ui/` – Placeholder `streamlit_app.py` (full code omitted).
- `docker-compose.yml`, `docker-compose.override.yml` – Run the FastAPI API and optional UI locally.
- `.gitignore` – Excludes config, data and patch files.

## Getting Started
1. Clone this repository and prepare your environment with Docker and Docker Compose.
2. Copy your local `config.yaml` (API, DB, and key settings) and place it alongside the code (the file is ignored by git).
3. Run `docker compose up -d` to start the API service; the UI service is optional.
4. Navigate to `http://localhost:8000/health` to verify the API is running. The dashboard (if enabled) is at `http://localhost:8501/`.
</details>

<details>
<summary>中文</summary>

# Alpha Sentinel 本地版 — 项目概述

## 已完成功能
- **本地 Docker Compose 部署** – 运行 FastAPI 后端和可选的 Streamlit UI，利用 SQLite 数据库持久化数据。
- **TokenList 监视器（P3.0）** – 定期获取并比对 Token 列表，写入告警并更新 `/state.meta`。
- **控制面端点接** – 提供健康检查、状态查询、刷新 Token List、调整推送/翻译设置及查看源状态等接口。
- **Streamlit 仪表盘** – 展示监控交易对的 24小时/15秒指标、最新告警及内部历史图表。
- **K 线图** – 集成自动刷新的币安蜢灯图，以及内部 15 秒收盘价与成交量图。
- **Sources 状态页** – 通过 API 和 UI 显示 TokenList 和 BSC 监视器的当前状态。

## 未完成/未来工作
- **BSC 链上监视器（P3.2）** – 仅实现了 watchlist 构建，链上扫描和告警默认关闭。
- **完整 UI 代码未公开** – 为避免暴露故前配置，此仓库未包含完整的 Streamlit UI 代码。
- 计划增加更多告警视图、数据同步和 CI 流水线。

## 目录结构
- `app/` – 控制面 (`control.py`) 和引擎入口 (`main.py`) 架构。
- `ui/` – `streamlit_app.py` 占位文件（完整版未提供）。
- `docker-compose.yml`、`docker-compose.override.yml` – 用于本地运行 API 和可选 UI 服务。
- `.gitignore` – 忽略配置文件、数据目录及补丁包。

## 快速开始
1. 克隆本仓库，并在本地准备好 Docker 与 Docker Compose 环境。
2. 在项目根目录放置你的 `config.yaml`（API、数据库和密钥等配置）该文件已被 `.gitignore` 忽略。
3. 运行 `docker compose up -d` 启动 API 服务（UI 服务可选）。
4. 访问 `http://localhost:8000/health` 确认 API 是否运行；如果启用了 UI，可访问 `http://localhost:8501/`。
</details>
