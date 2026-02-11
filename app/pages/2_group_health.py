import streamlit as st

from app.data.repo import get_group_health, get_group_trend
from app.domain.metrics import add_inactivity_column
from app.domain.types import InactivityBucket
from app.ui.components import risk_badge, trend_badge, data_table

st.markdown("## Saude dos Grupos")

health_df = get_group_health()
health_df = add_inactivity_column(health_df)

# Merge trend
trend_df = get_group_trend()
health_df = health_df.merge(
    trend_df[["group_id", "trend_pct"]], on="group_id", how="left"
)

# Filter by inactivity bucket
bucket_options = [b.value for b in InactivityBucket]
selected_buckets = st.multiselect(
    "Filtrar por status",
    options=bucket_options,
    default=bucket_options,
)

filtered = health_df[health_df["bucket_label"].isin(selected_buckets)]

if not filtered.empty:
    filtered = filtered.copy()
    filtered["Status"] = filtered["bucket"].apply(risk_badge)
    filtered["Tendencia"] = filtered["trend_pct"].apply(trend_badge)

    display = filtered[
        ["subject", "duration_label", "msg_24h", "msg_7d", "Status", "Tendencia"]
    ].copy()
    display.columns = [
        "Grupo", "Tempo Parado", "Msgs 24h", "Msgs 7d", "Status", "Tendencia"
    ]

    data_table(display)
    st.caption(f"{len(filtered)} grupos")
else:
    st.info("Nenhum grupo encontrado com os filtros selecionados.")
