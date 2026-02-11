import pandas as pd
import streamlit as st

from app.data.db import get_supabase


# ── Helpers ─────────────────────────────────────────────


def _parse_delta(interval: str) -> pd.Timedelta:
    parts = interval.split()
    value = int(parts[0])
    unit = parts[1].lower()
    if unit in ("hour", "hours"):
        return pd.Timedelta(hours=value)
    if unit in ("day", "days"):
        return pd.Timedelta(days=value)
    raise ValueError(f"Unknown interval: {interval}")


def _threshold_iso(interval: str) -> str:
    delta = _parse_delta(interval)
    return (pd.Timestamp.now(tz="UTC") - delta).isoformat()


def _effective_ts(df: pd.DataFrame) -> pd.Series:
    """COALESCE(message_timestamp, created_at) in Pandas."""
    ts = pd.to_datetime(df["message_timestamp"], utc=True, errors="coerce")
    created = pd.to_datetime(df["created_at"], utc=True, errors="coerce")
    return ts.fillna(created)


def _fetch_messages(
    since_iso: str | None = None,
    group_id: str | None = None,
    columns: str = "group_id,sender,push_name,message_timestamp,created_at",
) -> pd.DataFrame:
    """Fetch messages via Supabase API with pagination.

    Uses created_at as server-side pre-filter, then applies exact
    COALESCE(message_timestamp, created_at) filter in Python.
    """
    client = get_supabase()
    all_data: list[dict] = []
    offset = 0
    page_size = 1000

    while True:
        q = client.table("messages").select(columns)
        if since_iso:
            q = q.gte("created_at", since_iso)
        if group_id:
            q = q.eq("group_id", group_id)
        result = q.range(offset, offset + page_size - 1).execute()
        if not result.data:
            break
        all_data.extend(result.data)
        if len(result.data) < page_size:
            break
        offset += page_size

    if not all_data:
        return pd.DataFrame()

    df = pd.DataFrame(all_data)
    if "message_timestamp" in df.columns and "created_at" in df.columns:
        df["effective_ts"] = _effective_ts(df)
        if since_iso:
            threshold = pd.Timestamp(since_iso, tz="UTC")
            df = df[df["effective_ts"] >= threshold]
    return df


# ── Public functions ────────────────────────────────────


@st.cache_data(ttl=120)
def get_all_groups() -> pd.DataFrame:
    client = get_supabase()
    result = client.table("groups").select("id,subject").order("subject").execute()
    return pd.DataFrame(result.data) if result.data else pd.DataFrame(columns=["id", "subject"])


@st.cache_data(ttl=120)
def get_total_groups() -> int:
    client = get_supabase()
    result = client.table("groups").select("id", count="exact").limit(1).execute()
    return result.count or 0


@st.cache_data(ttl=60)
def get_total_messages(interval: str = "24 hours") -> int:
    since = _threshold_iso(interval)
    msgs = _fetch_messages(since_iso=since, columns="message_timestamp,created_at")
    return len(msgs)


@st.cache_data(ttl=60)
def get_group_health() -> pd.DataFrame:
    groups_df = get_all_groups()
    if groups_df.empty:
        return pd.DataFrame()

    now = pd.Timestamp.now(tz="UTC")
    client = get_supabase()

    # Last message per group (small query per group)
    last_msgs = []
    for _, g in groups_df.iterrows():
        gid = g["id"]
        result = (
            client.table("messages")
            .select("message_timestamp,created_at")
            .eq("group_id", gid)
            .order("created_at", desc=True)
            .limit(5)
            .execute()
        )
        if result.data:
            tmp = pd.DataFrame(result.data)
            max_ts = _effective_ts(tmp).max()
            last_msgs.append({"group_id": gid, "last_message_at": max_ts})
        else:
            last_msgs.append({"group_id": gid, "last_message_at": pd.NaT})

    last_df = pd.DataFrame(last_msgs)
    last_df["last_message_at"] = pd.to_datetime(
        last_df["last_message_at"], utc=True, errors="coerce"
    )
    last_df["inactive_seconds"] = last_df["last_message_at"].apply(
        lambda t: (now - t).total_seconds() if pd.notna(t) else None
    )

    # Volume from last 7 days
    since_7d = _threshold_iso("7 days")
    recent = _fetch_messages(since_iso=since_7d, columns="group_id,message_timestamp,created_at")

    result_df = groups_df.rename(columns={"id": "group_id"})
    result_df = result_df.merge(last_df, on="group_id", how="left")

    if not recent.empty:
        threshold_24h = now - pd.Timedelta(hours=24)
        msg_24h = (
            recent[recent["effective_ts"] >= threshold_24h]
            .groupby("group_id")
            .size()
            .reset_index(name="msg_24h")
        )
        msg_7d = recent.groupby("group_id").size().reset_index(name="msg_7d")
        result_df = result_df.merge(msg_24h, on="group_id", how="left")
        result_df = result_df.merge(msg_7d, on="group_id", how="left")

    for col in ("msg_24h", "msg_7d"):
        if col not in result_df.columns:
            result_df[col] = 0
        result_df[col] = result_df[col].fillna(0).astype(int)

    return result_df.sort_values("last_message_at", na_position="first").reset_index(drop=True)


@st.cache_data(ttl=120)
def get_group_trend() -> pd.DataFrame:
    since_14d = _threshold_iso("14 days")
    msgs = _fetch_messages(since_iso=since_14d, columns="group_id,message_timestamp,created_at")

    if msgs.empty:
        return pd.DataFrame(columns=["group_id", "msg_this_7d", "msg_prev_7d", "trend_pct"])

    now = pd.Timestamp.now(tz="UTC")
    threshold_7d = now - pd.Timedelta(days=7)

    msgs["window"] = msgs["effective_ts"].apply(
        lambda t: "this_7d" if t >= threshold_7d else "prev_7d"
    )

    pivot = (
        msgs.groupby(["group_id", "window"])
        .size()
        .unstack(fill_value=0)
        .reset_index()
    )
    for col in ("this_7d", "prev_7d"):
        if col not in pivot.columns:
            pivot[col] = 0

    pivot = pivot.rename(columns={"this_7d": "msg_this_7d", "prev_7d": "msg_prev_7d"})
    pivot["trend_pct"] = pivot.apply(
        lambda r: (
            (r["msg_this_7d"] - r["msg_prev_7d"]) / r["msg_prev_7d"]
            if r["msg_prev_7d"] > 0
            else None
        ),
        axis=1,
    )

    return pivot[["group_id", "msg_this_7d", "msg_prev_7d", "trend_pct"]]


@st.cache_data(ttl=60)
def get_group_ranking(interval: str = "24 hours") -> pd.DataFrame:
    since = _threshold_iso(interval)
    msgs = _fetch_messages(since_iso=since, columns="group_id,message_timestamp,created_at")

    if msgs.empty:
        return pd.DataFrame(columns=["group_id", "subject", "msg_count"])

    counts = msgs.groupby("group_id").size().reset_index(name="msg_count")
    groups_df = get_all_groups().rename(columns={"id": "group_id"})
    result = counts.merge(groups_df, on="group_id", how="left")
    return result.sort_values("msg_count", ascending=False).reset_index(drop=True)


@st.cache_data(ttl=60)
def get_hourly_volume() -> pd.DataFrame:
    since_7d = _threshold_iso("7 days")
    msgs = _fetch_messages(since_iso=since_7d, columns="message_timestamp,created_at")

    if msgs.empty:
        return pd.DataFrame(columns=["hour_bucket", "msg_count"])

    msgs["hour_bucket"] = msgs["effective_ts"].dt.floor("h")
    result = msgs.groupby("hour_bucket").size().reset_index(name="msg_count")
    return result.sort_values("hour_bucket")


@st.cache_data(ttl=60)
def get_member_ranking(interval: str = "7 days") -> pd.DataFrame:
    since = _threshold_iso(interval)
    msgs = _fetch_messages(since_iso=since)

    if msgs.empty:
        return pd.DataFrame(
            columns=["group_id", "group_name", "sender", "push_name", "msg_count", "active_days"]
        )

    groups_df = get_all_groups().rename(columns={"id": "group_id", "subject": "group_name"})

    msgs = msgs.sort_values("effective_ts")
    msgs["date"] = msgs["effective_ts"].dt.date

    agg = (
        msgs.groupby(["group_id", "sender"])
        .agg(
            push_name=("push_name", "last"),
            msg_count=("date", "count"),
            active_days=("date", "nunique"),
        )
        .reset_index()
    )

    result = agg.merge(groups_df, on="group_id", how="left")
    return result.sort_values("msg_count", ascending=False).reset_index(drop=True)


@st.cache_data(ttl=60)
def get_group_hourly(group_id: str) -> pd.DataFrame:
    since_7d = _threshold_iso("7 days")
    msgs = _fetch_messages(
        since_iso=since_7d, group_id=group_id, columns="message_timestamp,created_at"
    )

    if msgs.empty:
        return pd.DataFrame(columns=["hour_bucket", "msg_count"])

    msgs["hour_bucket"] = msgs["effective_ts"].dt.floor("h")
    result = msgs.groupby("hour_bucket").size().reset_index(name="msg_count")
    return result.sort_values("hour_bucket")


@st.cache_data(ttl=60)
def get_group_members(group_id: str, interval: str = "7 days") -> pd.DataFrame:
    since = _threshold_iso(interval)
    msgs = _fetch_messages(since_iso=since, group_id=group_id)

    if msgs.empty:
        return pd.DataFrame(columns=["sender", "push_name", "msg_count", "active_days"])

    msgs = msgs.sort_values("effective_ts")
    msgs["date"] = msgs["effective_ts"].dt.date

    result = (
        msgs.groupby("sender")
        .agg(
            push_name=("push_name", "last"),
            msg_count=("date", "count"),
            active_days=("date", "nunique"),
        )
        .reset_index()
    )

    return result.sort_values("msg_count", ascending=False).reset_index(drop=True)


@st.cache_data(ttl=60)
def get_group_summary(group_id: str) -> pd.DataFrame:
    client = get_supabase()
    now = pd.Timestamp.now(tz="UTC")

    # Last message for this group
    result = (
        client.table("messages")
        .select("message_timestamp,created_at")
        .eq("group_id", group_id)
        .order("created_at", desc=True)
        .limit(5)
        .execute()
    )

    if not result.data:
        return pd.DataFrame([{"last_message_at": None, "msg_24h": 0, "msg_7d": 0}])

    tmp = pd.DataFrame(result.data)
    last_ts = _effective_ts(tmp).max()

    # Volume from last 7 days
    since_7d = _threshold_iso("7 days")
    msgs = _fetch_messages(
        since_iso=since_7d, group_id=group_id, columns="message_timestamp,created_at"
    )

    msg_24h = 0
    msg_7d = 0
    if not msgs.empty:
        threshold_24h = now - pd.Timedelta(hours=24)
        msg_24h = int((msgs["effective_ts"] >= threshold_24h).sum())
        msg_7d = len(msgs)

    return pd.DataFrame([{
        "last_message_at": last_ts,
        "msg_24h": msg_24h,
        "msg_7d": msg_7d,
    }])
