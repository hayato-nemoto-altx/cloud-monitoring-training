#!/usr/bin/env python3
"""監視ルールの発報・通知テストに使う擬似イベントJSONを生成するスクリプト"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

SCENARIOS = {
    "db_timeout": {
        "source": "app.log",
        "service": "order-api",
        "host": "prod-order-02",
        "level": "error",
        "error_code": "DB_CONNECTION_TIMEOUT",
        "retry": {"attempt": 3, "max_attempts": 3, "is_final_attempt": True},
        "message": "Could not connect to primary RDS instance within 5,000ms",
    },
    "retry_recovered": {
        "source": "app.log",
        "service": "payment-service",
        "host": "novamart-prod-payment-fn",
        "level": "warn",
        "error_code": "GATEWAY_TIMEOUT",
        "retry": {"attempt": 1, "max_attempts": 3, "is_final_attempt": False},
        "message": "Attempt 1 timed out; automatic retry scheduled",
    },
    "disk_full": {
        "source": "aws.cloudwatch",
        "service": "inventory-worker",
        "host": "prod-inv-01",
        "level": "error",
        "error_code": "DISK_USAGE_CRITICAL",
        "retry": {"attempt": 1, "max_attempts": 1, "is_final_attempt": True},
        "message": "Disk usage on /var/log reached 94.2% (threshold: 90.0%)",
    },
    "lambda_oom": {
        "source": "aws.lambda",
        "service": "sales-report-batch",
        "host": "novamart-prod-sales-fn",
        "level": "error",
        "error_code": None,
        "retry": {"attempt": 2, "max_attempts": 2, "is_final_attempt": True},
        "message": "Runtime exited with error: signal: killed (Runtime.OutOfMemory)",
    },
}


def main():
    parser = argparse.ArgumentParser(description="テスト用の擬似イベントJSONを生成します")
    parser.add_argument("--scenario", choices=list(SCENARIOS.keys()), default="db_timeout", help="生成するシナリオ")
    parser.add_argument("--env", choices=["dev", "stg", "prod"], default="prod", help="環境名")
    parser.add_argument("--output", help="保存先ファイルパス（省略時は標準出力に表示）")
    args = parser.parse_args()

    event = {
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "env": args.env,
        **SCENARIOS[args.scenario],
    }

    text = json.dumps(event, ensure_ascii=False, indent=2)
    if args.output:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
        print(f"テストイベントを出力しました -> {out}")
    else:
        print(text)


if __name__ == "__main__":
    main()
