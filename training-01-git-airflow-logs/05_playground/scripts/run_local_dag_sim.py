#!/usr/bin/env python3
"""Dockerが使えないPC環境向け：AirflowのDAGとTaskの階層・リトライ・失敗伝播をターミナルで再現するシミュレータ"""
import argparse
import json
from datetime import datetime, timedelta, timezone


def emit_log(ts, dag_id, task_id, try_num, task_state, dag_state, status, msg):
    record = {
        "timestamp": ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "amazon_mwaa",
        "account_tag": "hakuryuu",
        "env": "stg",
        "dag_id": dag_id,
        "task_id": task_id,
        "try_number": try_num,
        "task_state": task_state,
        "dag_state": dag_state,
        "status": status,
        "message": msg,
    }
    print(json.dumps(record, ensure_ascii=False))


def run_daily_sales():
    print("=== [Sim] DAG: daily_sales_pipeline (全4タスク正常完走シナリオ) ===")
    t = datetime(2026, 11, 25, 0, 0, 0, tzinfo=timezone.utc)
    steps = [
        ("extract_csv_from_s3", "S3から日次売上CSVを取得しました (12,450行)"),
        ("validate_csv_schema", "カラム数・必須項目のバリデーションOK"),
        ("load_to_snowflake", "Snowflake MART.DAILY_SALES へのロード完了"),
        ("notify_completion", "日次バッチ正常完了通知を送信しました"),
    ]
    for i, (task_id, msg) in enumerate(steps, 1):
        t += timedelta(seconds=15)
        dag_st = "success" if i == len(steps) else "running"
        emit_log(t, "daily_sales_pipeline", task_id, 1, "success", dag_st, "info", msg)


def run_delivery_integration(fail_task=False):
    mode_str = "特定Task失敗シナリオ" if fail_task else "全Task正常シナリオ"
    print(f"=== [Sim] DAG: delivery_system_integration ({mode_str}) ===")
    t = datetime(2026, 11, 25, 21, 50, 0, tzinfo=timezone.utc)
    emit_log(t, "delivery_system_integration", "fetch_source_data", 1, "success", "running", "info", "連携元データ5,200件を取得")

    t += timedelta(seconds=40)
    emit_log(t, "delivery_system_integration", "nexus_connector", 1, "up_for_retry", "running", "warn", "NEXUS API一時応答遅延(503) -> 60秒後に自動リトライ")
    t += timedelta(seconds=65)
    emit_log(t, "delivery_system_integration", "nexus_connector", 2, "success", "running", "info", "リトライ2回目でNEXUS連携成功")

    if not fail_task:
        t += timedelta(seconds=20)
        emit_log(t, "delivery_system_integration", "rcspush_mpf_api_executor", 1, "success", "running", "info", "RCS Push API連携成功")
        t += timedelta(seconds=10)
        emit_log(t, "delivery_system_integration", "update_audit_log", 1, "success", "success", "info", "全連携タスク完了・監査ログ更新")
    else:
        t += timedelta(seconds=25)
        emit_log(t, "delivery_system_integration", "rcspush_mpf_api_executor", 1, "up_for_retry", "running", "warn", "接続エラー発生・リトライ実行中 (1/2)")
        t += timedelta(seconds=60)
        emit_log(t, "delivery_system_integration", "rcspush_mpf_api_executor", 2, "failed", "running", "error", "最大リトライ到達によりTask失敗: 認証トークン期限切れ")
        t += timedelta(seconds=2)
        emit_log(t, "delivery_system_integration", "update_audit_log", 0, "upstream_failed", "failed", "error", "上流Task(rcspush_mpf_api_executor)失敗のため後続スキップ・DAG全体failed確定")


def main():
    parser = argparse.ArgumentParser(description="ローカルAirflow DAG/Task 挙動シミュレータ")
    parser.add_argument("--dag", choices=["daily_sales_pipeline", "delivery_system_integration"], default="daily_sales_pipeline")
    parser.add_argument("--fail-task", action="store_true", help="delivery_system_integration で特定Taskを失敗させる")
    args = parser.parse_args()

    if args.dag == "daily_sales_pipeline":
        run_daily_sales()
    else:
        run_delivery_integration(fail_task=args.fail_task)


if __name__ == "__main__":
    main()
