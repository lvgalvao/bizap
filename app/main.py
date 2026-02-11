import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st

from app.ui.theme import inject_css
from app.ui.components import sidebar_filters

st.set_page_config(
    page_title="Bizap",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_css()

# Shared sidebar filters — stored in session_state for pages
interval, selected_group_id, period_label = sidebar_filters()
st.session_state["interval"] = interval
st.session_state["selected_group_id"] = selected_group_id
st.session_state["period_label"] = period_label

pg = st.navigation([
    st.Page("pages/1_overview.py", title="Overview", default=True),
    st.Page("pages/2_group_health.py", title="Saude dos Grupos"),
    st.Page("pages/3_engagement.py", title="Engajamento"),
    st.Page("pages/4_group_detail.py", title="Detalhe do Grupo"),
])
pg.run()
