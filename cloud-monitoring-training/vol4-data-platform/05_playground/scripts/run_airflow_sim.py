#!/usr/bin/env python3
"""Docker が利用できない環境向け：Airflow DAG (novamart_daily_mart_etl) の状態遷移・ログ出力シミュレータ"""
import argparse
from datetime import datetime, timedelta, timezone
import json


def emit(ts: datetime, task_id: str, try_num: int, task_state: str, dag_state: str, status: str, msg: str):
    rec = {
        "timestamp": ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "airflow.task",
        "env": "prod",
        "dag_id": "novamart_daily_mart_etl",
        "task_id": task_id,
        "try_number": try_num,
        "task_state": task_state,
        "dag_state": dag_state,
        "status": status,
        "message": msg,
    }
    print(json.dumps(rec, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description="Airflow DAG / Task 状態遷移シミュレータ")
    parser.add_argument(
        "--mode",
        choices=["success_after_retry", "task_failed"],
        default="success_after_retry",
        help="success_after_retry: 一時リトライ後に全Task完走 / task_failed: 在庫ロード確定失敗＆後続スキップ",
    )
    args = parser.parse_args()

    t = datetime(2026, 12, 1, 2, 0, 0, tzinfo=timezone.utc)
    print(f"=== [Airflow Simulator] DAG: novamart_daily_mart_etl (mode={args.mode}) ===")

    emit(t, "extract_orders_s3", 1, "success", "running", "info", "S3から日次注文・在庫CSVファイルを取得完了")

    t += timedelta(seconds=20)
    emit(t, "load_orders_snowflake_raw", 1, "up_for_retry", "running", "warn", "一時的な通信応答遅延が発生。自動リトライ(2回目)を予約します")

    t += timedelta(seconds=30)
    emit(t, "load_orders_snowflake_raw", 2, "success", "running", "info", "リトライ2回目で Snowflake RAW.ORDERS へのロード完了")

    if args.mode == "success_after_retry":
        t += timedelta(seconds=15)
        emit(t, "load_inventory_snowflake_raw", 1, "success", "running", "info", "Snowflake RAW.INVENTORY へのロード完了")
        t += timedelta(seconds=25)
        emit(t, "build_daily_sales_mart", 1, "success", "success", "info", "MART.DAILY_SALES_SUMMARY の集計更新が正常完了しました")
    else:
        t += timedelta(seconds=15)
        emit(t, "load_inventory_snowflake_raw", 1, "up_for_retry", "running", "warn", "CSVカラム数不一致エラー発生。リトライを予約します (1/2)")
        t += timedelta(seconds=30)
        emit(
            t,
            "load_inventory_snowflake_raw",
            2,
            "failed",
            "running",
            "error",
            "最大リトライ到達によりTask確定失敗: CSV_COLUMN_MISMATCH on warehouse inventory file",
        )
        t += timedelta(seconds=2)
        emit(
            t,
            "build_daily_sales_mart",
            0,
            "upstream_failed",
            "failed",
            "warn",
            "上流Task (load_inventory_snowflake_raw) が失敗したため実行をスキップしました",
        )


if __name__ == "__main__":
    main()
