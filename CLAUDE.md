# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Bizap** is a WhatsApp Group Health Dashboard — a BI/analytics system built with Streamlit for monitoring WhatsApp group activity and engagement. Single-tenant, single-user (community/operations manager). The PRD is in `.llm/prd.MD` (Portuguese).

## Tech Stack

- **Python 3.12+**
- **Streamlit 1.36+** (frontend with `st.navigation` multipage)
- **Supabase** (Postgres data source, accessed via REST API)
- **supabase-py** (Python client — PostgREST, no direct SQL)
- **Pandas** (all KPI aggregations done client-side)
- **Plotly** (visualization)
- **Docker** (containerized deployment)

## Architecture

Data flows: **Supabase REST API → Pandas (aggregation) → Streamlit (render)**

No raw SQL, no SQLAlchemy, no RPCs. All data is fetched via `supabase-py` `.table().select()` with server-side filters on `created_at`, then COALESCE logic and aggregations are computed in Pandas.

```
bizap/
├── app/
│   ├── main.py              # Streamlit entrypoint (st.navigation, sidebar, CSS)
│   ├── pages/
│   │   ├── 1_overview.py    # Dashboard: cards, risk table, hourly chart, ranking
│   │   ├── 2_group_health.py # All groups: inactivity, volume, trend
│   │   ├── 3_engagement.py  # Member ranking (7d/30d toggle)
│   │   └── 4_group_detail.py # Single group: summary, hourly chart, top members
│   ├── data/
│   │   ├── db.py            # Supabase client (cached with @st.cache_resource)
│   │   └── repo.py          # Data access: fetch via API + Pandas aggregation
│   ├── domain/
│   │   ├── metrics.py       # Business logic (inactivity buckets, trend, formatting)
│   │   └── types.py         # Enums (InactivityBucket, TrendDirection), PERIOD_OPTIONS
│   └── ui/
│       ├── components.py    # Reusable: metric_card, risk_badge, hourly_bar_chart, sidebar_filters
│       └── theme.py         # CSS injection, design tokens
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
├── .streamlit/config.toml
└── .llm/
    ├── prd.MD               # Product requirements (Portuguese)
    └── design.md            # Design system spec
```

## Data Layer (`app/data/repo.py`)

All repo functions follow the same pattern:
1. Fetch from Supabase API with `client.table("messages").select(columns).gte("created_at", threshold)`
2. Paginate automatically (1000 rows/page)
3. Compute `effective_ts = COALESCE(message_timestamp, created_at)` in Pandas
4. Aggregate (groupby, count, nunique) and return DataFrame
5. Cache with `@st.cache_data(ttl=60-120)`

Key functions: `get_group_health()`, `get_group_trend()`, `get_member_ranking()`, `get_group_ranking()`, `get_hourly_volume()`, `get_group_hourly()`, `get_group_members()`, `get_group_summary()`, `get_all_groups()`, `get_total_groups()`, `get_total_messages()`.

## Database Schema

Two tables in Postgres (Supabase):

- **`groups`**: `id` (TEXT PK, remoteJid), `subject`, `created_at`, `updated_at`
- **`messages`**: `id` (TEXT PK), `remote_jid`, `group_id` (FK→groups), `sender`, `content`, `push_name`, `message_timestamp`, `status`, `read_at`, `created_at`

## Key Conventions

- **Timestamp handling**: Always use `COALESCE(message_timestamp, created_at)` — implemented as `_effective_ts()` in repo.py
- **Server-side filter**: Use `gte("created_at", threshold)` on API calls, then apply exact COALESCE filter in Python
- **Caching**: `@st.cache_data(ttl=60)` for volatile data, `ttl=120` for stable data (groups, trends)
- **Privacy**: Never fetch `content` column — repo selects only needed columns
- **Member identity**: `sender` is stable; `push_name` shown as most recent (last in time-sorted group)
- **Groups with no messages**: `inactive_seconds = None`, classified as `InactivityBucket.NEVER`
- **Hourly charts**: Always render full 7-day range (168 hours), filling gaps with zero
- **Pagination**: `_fetch_messages()` auto-paginates at 1000 rows/page

## Design System

Personality: **Precision & Density**. Full spec in `.llm/design.md`.

- Cool slate palette, borders-only (no shadows), 4px grid
- Cards: 0.5px border, 12px padding, 6px radius
- Tables: 13px tabular-nums, 8px 12px cell padding
- CSS injected via `theme.inject_css()` in main.py (applies to all pages via st.navigation)

## Environment

Credentials in `.env` (gitignored):
- `SUPABASE_URL` — Supabase project URL
- `SUPABASE_KEY` — Service role key

## Development Commands

```bash
# Local
pip install -r requirements.txt
streamlit run app/main.py

# Docker
docker compose up --build
# → http://localhost:8501
```
