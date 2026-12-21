#!/usr/bin/env python3
"""検証試験（テスト発報）用の擬似監視イベントJSONを生成するスクリプト"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

SCENARIOS = {
    "mwaa_cpu_high": {
        "source": "amazon_cloudwatch",
        "account_tag": "hubble",
        "status": "error",
        "event_object": "MWAA_CPU_High_80",
        "metric_value": 86.4,
        "threshold": 80.0,
        "message": "[Test] MWAA worker CPU usage exceeded 80% threshold",
    },
    "mwaa_task_failed": {
        "source": "amazon_mwaa",
        "account_tag": "hakuryuu",
        "status": "error",
        "event_object": "MWAATaskFailed",
        "dag_id": "delivery_system_integration",
        "task_id": "rcspush_mpf_api_executor",
        "message": "[Test] Airflow task failed after max retries",
    },
    "bridge_session_high": {
        "source": "tableau_bridge",
        "account_tag": "eigyo_dx",
        "status": "error",
        "event_object": "BridgeSessionLimitExceeded",
        "active_sessions": 29,
        "threshold": 25,
        "message": "[Test] Tableau Cloud Bridge concurrent sessions exceeded 25",
    },
}


def main():
    parser = argparse.ArgumentParser(description="指定シナリオのテストイベントJSONを生成します")
    parser.add_argument(
        "--scenario",
        choices=list(SCENARIOS.keys()),
        default="mwaa_cpu_high",
        help="生成するイベントシナリオ名",
    )
    parser.add_argument("--env", choices=["stg", "prd"], default="stg", help="環境タグ（テスト時は stg 推奨）")
    parser.add_argument("--output", help="出力先ファイルパス（省略時は画面に表示）")
    args = parser.parse_args()

    payload = {
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "env": args.env,
        **SCENARIOS[args.scenario],
    }

    formatted = json.dumps(payload, ensure_ascii=False, indent=2)
    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(formatted + "\n", encoding="utf-8")
        print(f"テストイベントを書き出しました -> {out_path}")
    else:
        print(formatted)


if __name__ == "__main__":
    main()
