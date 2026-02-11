import pandas as pd

from app.domain.types import InactivityBucket, TrendDirection


def classify_inactivity(seconds) -> InactivityBucket:
    if seconds is None or pd.isna(seconds):
        return InactivityBucket.NEVER
    seconds = float(seconds)
    if seconds <= 3600:
        return InactivityBucket.ACTIVE
    if seconds <= 10800:
        return InactivityBucket.OVER_1H
    if seconds <= 21600:
        return InactivityBucket.OVER_3H
    if seconds <= 86400:
        return InactivityBucket.OVER_6H
    return InactivityBucket.OVER_24H


def format_duration(seconds) -> str:
    if seconds is None or pd.isna(seconds):
        return "Nunca teve mensagem"
    seconds = float(seconds)
    if seconds < 60:
        return f"{int(seconds)}s"
    if seconds < 3600:
        return f"{int(seconds // 60)}min"
    if seconds < 86400:
        hours = int(seconds // 3600)
        mins = int((seconds % 3600) // 60)
        return f"{hours}h {mins}min"
    days = int(seconds // 86400)
    hours = int((seconds % 86400) // 3600)
    return f"{days}d {hours}h"


def format_trend(pct) -> str:
    if pct is None or pd.isna(pct):
        return "—"
    pct_val = pct * 100
    sign = "+" if pct_val > 0 else ""
    return f"{sign}{pct_val:.0f}%"


def get_trend_direction(pct) -> TrendDirection:
    if pct is None or pd.isna(pct):
        return TrendDirection.STABLE
    if pct > 0.05:
        return TrendDirection.UP
    if pct < -0.05:
        return TrendDirection.DOWN
    return TrendDirection.STABLE


def add_inactivity_column(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["bucket"] = df["inactive_seconds"].apply(classify_inactivity)
    df["bucket_label"] = df["bucket"].apply(lambda b: b.value)
    df["duration_label"] = df["inactive_seconds"].apply(format_duration)
    return df


def count_by_inactivity_bucket(df: pd.DataFrame) -> dict:
    counts = {}
    for bucket in InactivityBucket:
        counts[bucket] = int((df["bucket"] == bucket).sum())
    return counts
