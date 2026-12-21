#!/usr/bin/env python3
"""オフライン検証用：Python標準 sqlite3 で Snowflake の RAW / MART / OPS スキーマと DATEDIFF を再現するモジュール"""
from datetime import datetime, timedelta, timezone
import re
import sqlite3


def _parse_ts(val) -> datetime | None:
    if val is None:
        return None
    s = str(val).strip().rstrip("Z")
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(s[:19], fmt)
        except ValueError:
            continue
    return None


def _sqlite_datediff(unit: str, start_val, end_val):
    if start_val is None or end_val is None:
        return None
    dt_start = _parse_ts(start_val)
    dt_end = _parse_ts(end_val)
    if dt_start is None or dt_end is None:
        return None
    diff_sec = (dt_end - dt_start).total_seconds()
    u = str(unit).strip().lower().strip("'")
    if u in ("minute", "minutes", "min", "mi"):
        return int(round(diff_sec / 60.0))
    if u in ("hour", "hours", "hr", "hh"):
        return int(round(diff_sec / 3600.0))
    if u in ("day", "days", "dd"):
        return int(round(diff_sec / 86400.0))
    return int(round(diff_sec))


def normalize_snowflake_sql(sql: str) -> str:
    """Snowflake SQL の CURRENT_TIMESTAMP() 等を SQLite 互換へ軽量変換する"""
    s = re.sub(r"--[^\n]*", "", sql)
    s = re.sub(r"\bCURRENT_TIMESTAMP\s*\(\s*\)", "CURRENT_TIMESTAMP", s, flags=re.IGNORECASE)
    s = re.sub(r"\bCURRENT_DATE\s*\(\s*\)", "CURRENT_DATE", s, flags=re.IGNORECASE)
    s = re.sub(r"::[A-Z0-9_]+", "", s, flags=re.IGNORECASE)
    return s.strip().rstrip(";")


def create_mock_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.create_function("DATEDIFF", 3, _sqlite_datediff)

    conn.execute("ATTACH DATABASE ':memory:' AS RAW")
    conn.execute("ATTACH DATABASE ':memory:' AS MART")
    conn.execute("ATTACH DATABASE ':memory:' AS OPS")

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    fmt = lambda dt: dt.strftime("%Y-%m-%d %H:%M:%S")
    today_str = now.strftime("%Y-%m-%d")

    # 1. MART.DAILY_SALES_SUMMARY (updated 15 minutes ago)
    conn.execute("""
        CREATE TABLE MART.DAILY_SALES_SUMMARY (
            SALES_DATE TEXT,
            STORE_CHANNEL TEXT,
            TOTAL_ORDERS INTEGER,
            GROSS_SALES_JPY INTEGER,
            UPDATED_AT TEXT
        )
    """)
    t_15m = fmt(now - timedelta(minutes=15))
    conn.executemany(
        "INSERT INTO MART.DAILY_SALES_SUMMARY VALUES (?, ?, ?, ?, ?)",
        [
            (today_str, "WEB", 1420, 8520000, t_15m),
            (today_str, "MOBILE_APP", 1980, 9940000, t_15m),
            (today_str, "PARTNER_API", 310, 2480000, t_15m),
        ],
    )

    # 2. MART.INVENTORY_SNAPSHOT (updated 320 minutes ago -> stale! TOKYO_EAST BEVERAGE has 6 stockouts)
    conn.execute("""
        CREATE TABLE MART.INVENTORY_SNAPSHOT (
            WAREHOUSE_CODE TEXT,
            CATEGORY TEXT,
            SKU_CODE TEXT,
            AVAILABLE_QTY INTEGER,
            UPDATED_AT TEXT
        )
    """)
    t_320m = fmt(now - timedelta(minutes=320))
    conn.executemany(
        "INSERT INTO MART.INVENTORY_SNAPSHOT VALUES (?, ?, ?, ?, ?)",
        [
            ("TOKYO_EAST", "BEVERAGE", "SKU-101", 0, t_320m),
            ("TOKYO_EAST", "BEVERAGE", "SKU-102", 0, t_320m),
            ("TOKYO_EAST", "BEVERAGE", "SKU-103", 0, t_320m),
            ("TOKYO_EAST", "BEVERAGE", "SKU-104", 0, t_320m),
            ("TOKYO_EAST", "BEVERAGE", "SKU-105", 0, t_320m),
            ("TOKYO_EAST", "BEVERAGE", "SKU-106", 0, t_320m),
            ("TOKYO_EAST", "BEVERAGE", "SKU-107", 120, t_320m),
            ("TOKYO_EAST", "ELECTRONICS", "SKU-201", 45, t_320m),
            ("TOKYO_EAST", "ELECTRONICS", "SKU-202", 0, t_320m),
            ("OSAKA_WEST", "BEVERAGE", "SKU-301", 80, t_320m),
            ("OSAKA_WEST", "BEVERAGE", "SKU-302", 0, t_320m),
            ("OSAKA_WEST", "DAILY_GOODS", "SKU-401", 60, t_320m),
        ],
    )

    # 3. RAW.ORDER_INGEST_QUEUE
    conn.execute("""
        CREATE TABLE RAW.ORDER_INGEST_QUEUE (
            ORDER_ID TEXT,
            SOURCE_CHANNEL TEXT,
            INGEST_STATUS TEXT,
            CREATED_AT TEXT
        )
    """)
    queue_rows = [
        ("ORD-9001", "WEB", "COMPLETED", fmt(now - timedelta(minutes=30))),
        ("ORD-9002", "WEB", "PENDING", fmt(now - timedelta(minutes=4))),
        ("ORD-9003", "MOBILE_APP", "PENDING", fmt(now - timedelta(minutes=6))),
    ]
    error_ages = [95, 92, 88, 85, 80, 76, 70, 65, 61, 58, 55, 50]
    for idx, mins in enumerate(error_ages, 4):
        queue_rows.append((f"ORD-90{idx:02d}", "PARTNER_API", "ERROR", fmt(now - timedelta(minutes=mins))))
    conn.executemany("INSERT INTO RAW.ORDER_INGEST_QUEUE VALUES (?, ?, ?, ?)", queue_rows)

    # 4. OPS.BATCH_RUN_LOG
    conn.execute("""
        CREATE TABLE OPS.BATCH_RUN_LOG (
            RUN_ID TEXT,
            JOB_NAME TEXT,
            TARGET_TABLE TEXT,
            STATUS TEXT,
            ERROR_CODE TEXT,
            ERROR_ROWS INTEGER,
            EXECUTED_AT TEXT
        )
    """)
    conn.executemany(
        "INSERT INTO OPS.BATCH_RUN_LOG VALUES (?, ?, ?, ?, ?, ?, ?)",
        [
            ("RUN-001", "load_daily_sales", "MART.DAILY_SALES_SUMMARY", "SUCCESS", None, 0, t_15m),
            ("RUN-002", "load_inventory_csv", "MART.INVENTORY_SNAPSHOT", "FAILED", "CSV_COLUMN_MISMATCH", 48, fmt(now - timedelta(minutes=300))),
            ("RUN-003", "load_inventory_csv", "MART.INVENTORY_SNAPSHOT", "FAILED", "CSV_COLUMN_MISMATCH", 52, fmt(now - timedelta(minutes=240))),
            ("RUN-004", "sync_partner_queue", "RAW.ORDER_INGEST_QUEUE", "FAILED", "JSON_PARSE_ERROR", 12, fmt(now - timedelta(minutes=50))),
        ],
    )
    conn.commit()
    return conn
