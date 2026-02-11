import streamlit as st

from app.data.repo import (
    get_total_groups,
    get_total_messages,
    get_group_health,
    get_group_ranking,
    get_hourly_volume,
    get_group_trend,
)
from app.domain.metrics import add_inactivity_column, count_by_inactivity_bucket
from app.domain.types import InactivityBucket
from app.ui.components import (
    metric_row,
    section_header,
    hourly_bar_chart,
    risk_badge,
    trend_badge,
    data_table,
)

interval = st.session_state.get("interval", "24 hours")
period_label = st.session_state.get("period_label", "24 horas")

st.markdown("## Overview")

# --- Metric cards ---
total_msgs = get_total_messages(interval)
total_groups = get_total_groups()

health_df = get_group_health()
health_df = add_inactivity_column(health_df)
bucket_counts = count_by_inactivity_bucket(health_df)

risk_3h = (
    bucket_counts[InactivityBucket.OVER_3H]
    + bucket_counts[InactivityBucket.OVER_6H]
    + bucket_counts[InactivityBucket.OVER_24H]
    + bucket_counts[InactivityBucket.NEVER]
)
risk_6h = (
    bucket_counts[InactivityBucket.OVER_6H]
    + bucket_counts[InactivityBucket.OVER_24H]
    + bucket_counts[InactivityBucket.NEVER]
)

metric_row([
    {"label": "MENSAGENS", "value": f"{total_msgs:,}", "sub": period_label},
    {"label": "GRUPOS", "value": str(total_groups), "sub": "total"},
    {"label": "EM RISCO > 3H", "value": str(risk_3h)},
    {"label": "EM RISCO > 6H", "value": str(risk_6h)},
])

st.markdown("")

# --- Two columns: chart + ranking ---
col1, col2 = st.columns([3, 2])

with col1:
    section_header("Volume por Hora (7 dias)")
    hourly_df = get_hourly_volume()
    hourly_bar_chart(hourly_df)

with col2:
    section_header(f"Top Grupos ({period_label})")
    ranking_df = get_group_ranking(interval)
    if not ranking_df.empty:
        display_df = ranking_df.head(10)[["subject", "msg_count"]].copy()
        display_df.columns = ["Grupo", "Mensagens"]
        display_df.index = range(1, len(display_df) + 1)
        st.dataframe(display_df, use_container_width=True, hide_index=False)
    else:
        st.info("Sem dados no periodo.")

# --- Risk table ---
st.markdown("")
section_header("Grupos em Risco Agora")

at_risk = health_df[health_df["bucket"] != InactivityBucket.ACTIVE].copy()
if not at_risk.empty:
    trend_df = get_group_trend()
    at_risk = at_risk.merge(
        trend_df[["group_id", "trend_pct"]], on="group_id", how="left"
    )
    at_risk["Status"] = at_risk["bucket"].apply(risk_badge)
    at_risk["Tendencia"] = at_risk["trend_pct"].apply(trend_badge)

    display_risk = at_risk[
        ["subject", "duration_label", "msg_24h", "Status", "Tendencia"]
    ].copy()
    display_risk.columns = ["Grupo", "Tempo Parado", "Msgs 24h", "Status", "Tendencia"]

    data_table(display_risk)
else:
    st.success("Todos os grupos estao ativos!")
