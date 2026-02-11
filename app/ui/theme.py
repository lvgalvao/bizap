import streamlit as st

# Color tokens
SLATE_900 = "#0f172a"
SLATE_600 = "#475569"
SLATE_400 = "#94a3b8"
SLATE_200 = "#e2e8f0"
SLATE_100 = "#f1f5f9"
SLATE_50 = "#f8fafc"
BLUE_600 = "#2563eb"
BLUE_50 = "#eff6ff"
BORDER = "rgba(0, 0, 0, 0.08)"

# Status colors
RED_600 = "#dc2626"
RED_50 = "#fef2f2"
AMBER_600 = "#d97706"
AMBER_50 = "#fffbeb"
GREEN_600 = "#16a34a"
GREEN_50 = "#f0fdf4"


def inject_css():
    st.markdown("""
    <style>
    /* Global typography */
    html, body, [class*="css"] {
        font-family: system-ui, -apple-system, sans-serif;
        color: #0f172a;
    }

    .block-container {
        padding-top: 2rem;
        padding-bottom: 1rem;
    }

    /* Metric cards */
    .metric-card {
        border: 0.5px solid rgba(0, 0, 0, 0.08);
        border-radius: 6px;
        padding: 12px;
        background: #fff;
    }
    .metric-card .metric-label {
        font-size: 11px;
        font-weight: 500;
        color: #475569;
        margin-bottom: 4px;
        text-transform: uppercase;
        letter-spacing: 0.04em;
    }
    .metric-card .metric-value {
        font-size: 24px;
        font-weight: 600;
        font-family: 'SF Mono', 'Consolas', monospace;
        font-variant-numeric: tabular-nums;
        color: #0f172a;
        line-height: 1.2;
    }
    .metric-card .metric-sub {
        font-size: 11px;
        color: #94a3b8;
        margin-top: 2px;
    }

    /* Badges */
    .badge {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 4px;
        font-size: 12px;
        font-weight: 500;
        line-height: 1.5;
    }
    .badge-red { background: #fef2f2; color: #dc2626; }
    .badge-amber { background: #fffbeb; color: #d97706; }
    .badge-green { background: #f0fdf4; color: #16a34a; }
    .badge-gray { background: #f1f5f9; color: #475569; }

    /* Section header */
    .section-header {
        font-size: 14px;
        font-weight: 600;
        color: #0f172a;
        padding-bottom: 8px;
        margin-bottom: 12px;
        border-bottom: 1px solid rgba(0, 0, 0, 0.08);
    }

    /* HTML tables (risk table, health table) */
    .data-table {
        width: 100%;
        overflow-x: auto;
    }
    .data-table table {
        width: 100%;
        border-collapse: collapse;
        font-size: 13px;
        font-variant-numeric: tabular-nums;
    }
    .data-table th {
        text-align: left;
        font-size: 11px;
        font-weight: 500;
        color: #475569;
        padding: 8px 12px;
        border-bottom: 2px solid rgba(0, 0, 0, 0.08);
        text-transform: uppercase;
        letter-spacing: 0.04em;
    }
    .data-table td {
        padding: 8px 12px;
        border-bottom: 1px solid rgba(0, 0, 0, 0.08);
        color: #0f172a;
    }

    /* Streamlit dataframe overrides */
    .stDataFrame table {
        font-size: 13px !important;
        font-variant-numeric: tabular-nums;
    }
    .stDataFrame th {
        font-size: 11px !important;
        font-weight: 500 !important;
        color: #475569 !important;
        text-transform: uppercase;
        letter-spacing: 0.04em;
    }
    .stDataFrame td {
        padding: 8px 12px !important;
        border-bottom: 1px solid rgba(0, 0, 0, 0.08) !important;
    }

    /* Trend indicators */
    .trend-up { color: #16a34a; font-weight: 500; }
    .trend-down { color: #dc2626; font-weight: 500; }
    .trend-stable { color: #94a3b8; }

    /* Sidebar */
    section[data-testid="stSidebar"] {
        background-color: #f8fafc;
        border-right: 1px solid rgba(0, 0, 0, 0.08);
    }

    /* Hide Streamlit chrome */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    </style>
    """, unsafe_allow_html=True)
