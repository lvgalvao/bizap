import streamlit as st

from app.data.repo import get_member_ranking
from app.domain.types import PERIOD_OPTIONS
from app.ui.components import section_header

selected_group_id = st.session_state.get("selected_group_id")

st.markdown("## Engajamento de Membros")

member_period = st.radio(
    "Periodo",
    options=["7 dias", "30 dias"],
    horizontal=True,
    label_visibility="collapsed",
)
member_interval = PERIOD_OPTIONS[member_period]

members_df = get_member_ranking(member_interval)

if selected_group_id:
    members_df = members_df[members_df["group_id"] == selected_group_id]

if not members_df.empty:
    section_header(f"Ranking de Membros ({member_period})")

    display = members_df[["push_name", "group_name", "msg_count", "active_days"]].copy()
    display.columns = ["Membro", "Grupo", "Mensagens", "Dias Ativos"]
    display["Membro"] = display["Membro"].fillna("(sem nome)")
    display.index = range(1, len(display) + 1)

    st.dataframe(display.head(50), use_container_width=True, hide_index=False)
    st.caption(f"{len(members_df)} membros no periodo")
else:
    st.info("Sem dados de engajamento no periodo selecionado.")
