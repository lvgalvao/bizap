import pandas as pd
import streamlit as st

from app.data.repo import (
    get_all_groups,
    get_group_summary,
    get_group_hourly,
    get_group_members,
    get_group_trend,
)
from app.domain.metrics import format_duration, format_trend
from app.ui.components import metric_row, section_header, hourly_bar_chart

interval = st.session_state.get("interval", "24 hours")
period_label = st.session_state.get("period_label", "24 horas")
selected_group_id = st.session_state.get("selected_group_id")

st.markdown("## Detalhe do Grupo")

# Group selector if not set in sidebar
if not selected_group_id:
    groups_df = get_all_groups()
    if groups_df.empty:
        st.warning("Nenhum grupo encontrado.")
        st.stop()
    selected_subject = st.selectbox(
        "Selecione um grupo",
        options=groups_df["subject"].tolist(),
    )
    selected_group_id = groups_df.loc[
        groups_df["subject"] == selected_subject, "id"
    ].iloc[0]

# --- Summary cards ---
summary = get_group_summary(selected_group_id)

if not summary.empty:
    row = summary.iloc[0]
    inactive_secs = None
    if row["last_message_at"] is not None:
        now = pd.Timestamp.now(tz="America/Sao_Paulo")
        last = pd.Timestamp(row["last_message_at"])
        if last.tzinfo is None:
            last = last.tz_localize("America/Sao_Paulo")
        inactive_secs = (now - last).total_seconds()

    # Get trend for this group
    trend_df = get_group_trend()
    group_trend = trend_df.loc[trend_df["group_id"] == selected_group_id, "trend_pct"]
    trend_pct = group_trend.iloc[0] if not group_trend.empty else None

    metric_row([
        {
            "label": "ULTIMA MENSAGEM",
            "value": format_duration(inactive_secs),
            "sub": "tempo parado",
        },
        {"label": "MSGS 24H", "value": f"{int(row['msg_24h']):,}"},
        {"label": "MSGS 7D", "value": f"{int(row['msg_7d']):,}"},
        {"label": "TENDENCIA 7D", "value": format_trend(trend_pct)},
    ])

st.markdown("")

# --- Hourly chart ---
section_header("Volume por Hora (7 dias)")
hourly_df = get_group_hourly(selected_group_id)
hourly_bar_chart(hourly_df)

# --- Top members ---
st.markdown("")
section_header(f"Top Membros ({period_label})")
members_df = get_group_members(selected_group_id, interval)

if not members_df.empty:
    display = members_df[["push_name", "msg_count", "active_days"]].copy()
    display.columns = ["Membro", "Mensagens", "Dias Ativos"]
    display["Membro"] = display["Membro"].fillna("(sem nome)")
    display.index = range(1, len(display) + 1)

    st.dataframe(display, use_container_width=True, hide_index=False)
else:
    st.info("Sem mensagens no periodo selecionado.")
