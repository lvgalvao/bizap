import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app.domain.metrics import get_trend_direction
from app.domain.types import InactivityBucket, PERIOD_OPTIONS
from app.ui.theme import BLUE_600, SLATE_200, SLATE_600


def metric_card(label: str, value: str, sub: str = ""):
    sub_html = f'<div class="metric-sub">{sub}</div>' if sub else ""
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">{label}</div>
        <div class="metric-value">{value}</div>
        {sub_html}
    </div>
    """, unsafe_allow_html=True)


def metric_row(metrics: list[dict]):
    cols = st.columns(len(metrics))
    for col, m in zip(cols, metrics):
        with col:
            metric_card(m["label"], m["value"], m.get("sub", ""))


def risk_badge(bucket: InactivityBucket) -> str:
    badge_map = {
        InactivityBucket.ACTIVE: ("badge-green", "Ativo"),
        InactivityBucket.OVER_1H: ("badge-gray", "> 1h"),
        InactivityBucket.OVER_3H: ("badge-amber", "> 3h"),
        InactivityBucket.OVER_6H: ("badge-red", "> 6h"),
        InactivityBucket.OVER_24H: ("badge-red", "> 24h"),
        InactivityBucket.NEVER: ("badge-red", "Nunca"),
    }
    cls, label = badge_map.get(bucket, ("badge-gray", str(bucket.value)))
    return f'<span class="badge {cls}">{label}</span>'


def trend_badge(pct) -> str:
    if pct is None or pd.isna(pct):
        return '<span class="trend-stable">—</span>'
    direction = get_trend_direction(pct)
    val = pct * 100
    sign = "+" if val > 0 else ""
    cls_map = {"up": "trend-up", "down": "trend-down", "stable": "trend-stable"}
    arrow_map = {"up": "^", "down": "v", "stable": "~"}
    cls = cls_map[direction.value]
    arrow = arrow_map[direction.value]
    return f'<span class="{cls}">{arrow} {sign}{val:.0f}%</span>'


def section_header(title: str):
    st.markdown(f'<div class="section-header">{title}</div>', unsafe_allow_html=True)


def data_table(df: pd.DataFrame):
    """Render a DataFrame as a styled HTML table."""
    html = df.to_html(escape=False, index=False)
    st.markdown(f'<div class="data-table">{html}</div>', unsafe_allow_html=True)


def hourly_bar_chart(df: pd.DataFrame, height: int = 300):
    # Build full 7-day hourly range (always shown, even without messages)
    now = pd.Timestamp.now(tz="UTC").floor("h")
    full_range = pd.date_range(end=now, periods=7 * 24, freq="h")
    base = pd.DataFrame({"hour_bucket": full_range, "msg_count": 0})

    if not df.empty:
        df = df.copy()
        df["hour_bucket"] = pd.to_datetime(df["hour_bucket"], utc=True)
        base = base.merge(df[["hour_bucket", "msg_count"]], on="hour_bucket", how="left", suffixes=("_base", ""))
        base["msg_count"] = base["msg_count"].fillna(base["msg_count_base"]).astype(int)
        base = base.drop(columns=["msg_count_base"])

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=base["hour_bucket"],
        y=base["msg_count"],
        marker_color=BLUE_600,
        marker_line_width=0,
    ))
    fig.update_layout(
        height=height,
        margin=dict(l=0, r=0, t=8, b=0),
        plot_bgcolor="white",
        paper_bgcolor="white",
        font=dict(family="system-ui, sans-serif", size=12, color=SLATE_600),
        xaxis=dict(
            showgrid=False,
            tickformat="%d/%m %Hh",
            dtick=3600000 * 12,
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor=SLATE_200,
            gridwidth=0.5,
        ),
        bargap=0.15,
    )
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def sidebar_filters():
    """Render sidebar filters and return (interval, group_id, period_label)."""
    with st.sidebar:
        st.markdown("### Bizap")
        st.caption("WhatsApp Group Health")

        period_label = st.selectbox(
            "Periodo",
            options=list(PERIOD_OPTIONS.keys()),
            index=0,
            key="sidebar_period",
        )
        interval = PERIOD_OPTIONS[period_label]

        from app.data.repo import get_all_groups
        groups_df = get_all_groups()

        group_names = ["Todos"] + groups_df["subject"].fillna("(sem nome)").tolist()
        group_ids = [None] + groups_df["id"].tolist()

        selected_name = st.selectbox(
            "Grupo",
            options=group_names,
            index=0,
            key="sidebar_group",
        )
        idx = group_names.index(selected_name)
        selected_group_id = group_ids[idx]

        if st.button("Atualizar", use_container_width=True, key="sidebar_refresh"):
            st.cache_data.clear()

    return interval, selected_group_id, period_label
