#!/usr/bin/env python3
"""Vol.2 各コマ用の擬似クラウドログを生成し、Datadog HTTP Logs API v2 へ送信（またはローカル保存）するツール"""
import argparse
import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path


def load_env_file(env_path: Path) -> dict:
    vals = {}
    if not env_path.exists():
        return vals
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        vals[k.strip()] = v.strip().strip('"').strip("'")
    return vals


def normalize_site(raw_site: str) -> str:
    s = raw_site.strip().lower()
    for prefix in ("https://", "http://"):
        if s.startswith(prefix):
            s = s[len(prefix):]
    s = s.split("/")[0]
    if s == "app.datadoghq.com":
        return "datadoghq.com"
    if s == "app.datadoghq.eu":
        return "datadoghq.eu"
    return s


def make_json_entry(ts: datetime, env: str, service: str, host: str, level: str, error_code, msg: str, extra: dict | None = None):
    body = {
        "timestamp": ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "env": env,
        "service": service,
        "host": host,
        "level": level,
        "error_code": error_code,
        "message": msg,
    }
    if extra:
        body.update(extra)
    return {
        "ddsource": "novamart-app",
        "ddtags": f"env:{env},project:novamart",
        "hostname": host,
        "service": service,
        "status": level,
        **body,
    }


def make_legacy_text_entry(ts: datetime, level_upper: str, env: str, host: str, carrier: str, code: str, latency_ms: int, msg: str):
    ts_str = ts.strftime("%Y-%m-%dT%H:%M:%SZ")
    raw_line = (
        f'{ts_str} [{level_upper}] svc=shipping-gateway env={env} '
        f'host={host} carrier={carrier} code={code} latency={latency_ms}ms msg="{msg}"'
    )
    return {
        "ddsource": "novamart-legacy",
        "ddtags": f"env:{env},project:novamart",
        "hostname": host,
        "message": raw_line,
    }


def build_scenario(scenario: str) -> list[dict]:
    now = datetime.now(timezone.utc)
    logs = []

    if scenario == "mixed_baseline":
        logs = [
            make_json_entry(now - timedelta(seconds=40), "prod", "order-api", "prod-order-01", "info", None, "Order accepted (ORD-3001)"),
            make_json_entry(now - timedelta(seconds=30), "stg", "order-api", "stg-order-01", "error", "DB_CONNECTION_TIMEOUT", "Staging failover test timeout", {"retry": {"attempt": 3, "is_final_attempt": True}}),
            make_json_entry(now - timedelta(seconds=20), "prod", "payment-service", "prod-pay-01", "warn", "PAY_GW_503", "Gateway slow; retry 1/3 scheduled", {"retry": {"attempt": 1, "is_final_attempt": False}}),
            make_json_entry(now - timedelta(seconds=10), "prod", "payment-service", "prod-pay-01", "error", "PAY_GW_503", "Payment failed after 3 attempts (HTTP 503)", {"retry": {"attempt": 3, "is_final_attempt": True}}),
        ]

    elif scenario == "legacy_shipping":
        logs = [
            make_legacy_text_entry(now - timedelta(seconds=35), "INFO", "prod", "prod-ship-01", "FASTEXPRESS", "OK", 185, "Shipment label created"),
            make_legacy_text_entry(now - timedelta(seconds=25), "WARN", "prod", "prod-ship-02", "NEXTCARGO", "SHP_SLOW", 2240, "Carrier API slow response"),
            make_legacy_text_entry(now - timedelta(seconds=15), "ERROR", "prod", "prod-ship-01", "FASTEXPRESS", "SHP_503", 4610, "Carrier API upstream timeout"),
            make_legacy_text_entry(now - timedelta(seconds=5), "ERROR", "prod", "prod-ship-02", "FASTEXPRESS", "SHP_AUTH_401", 310, "Carrier API token unauthorized"),
        ]

    elif scenario == "burst_prod_error":
        # 4 actionable prod errors on (order-api, prod-order-02) -> triggers Multi Alert (>= 3)
        # Plus 1 user validation error and 1 stg error that should NOT trigger!
        for i in range(4):
            logs.append(
                make_json_entry(
                    now - timedelta(seconds=30 - i * 5),
                    "prod",
                    "order-api",
                    "prod-order-02",
                    "error",
                    "DB_CONNECTION_TIMEOUT",
                    f"Primary RDS connection timed out (attempt 3/3, seq={i+1})",
                    {"retry": {"attempt": 3, "is_final_attempt": True}},
                )
            )
        logs.append(make_json_entry(now - timedelta(seconds=8), "prod", "order-api", "prod-order-01", "error", "VALIDATION_ERROR", "Invalid postal code format (HTTP 400)", {"retry": {"attempt": 1, "is_final_attempt": True}}))
        logs.append(make_json_entry(now - timedelta(seconds=4), "stg", "order-api", "stg-order-01", "error", "DB_CONNECTION_TIMEOUT", "Staging test timeout", {"retry": {"attempt": 3, "is_final_attempt": True}}))

    elif scenario == "maint_downtime_test":
        # 4 errors on maintenance host (prod-order-maint-01) AND 4 errors on active host (prod-order-01)
        for i in range(4):
            logs.append(
                make_json_entry(
                    now - timedelta(seconds=35 - i * 4),
                    "prod",
                    "order-api",
                    "prod-order-maint-01",
                    "error",
                    "DB_CONNECTION_TIMEOUT",
                    f"[Planned Maint] Connection dropped during OS patch reboot (seq={i+1})",
                    {"retry": {"attempt": 3, "is_final_attempt": True}},
                )
            )
        for i in range(4):
            logs.append(
                make_json_entry(
                    now - timedelta(seconds=20 - i * 4),
                    "prod",
                    "order-api",
                    "prod-order-01",
                    "error",
                    "DB_CONNECTION_TIMEOUT",
                    f"[Real Outage] Active node DB pool exhausted (seq={i+1})",
                    {"retry": {"attempt": 3, "is_final_attempt": True}},
                )
            )

    elif scenario == "version_regression":
        # prod-pay-01 & prod-pay-02 run v2.4.0 cleanly; prod-pay-03 deployed v2.5.0 Canary and fails with PAY_GW_503!
        for i in range(4):
            logs.append(make_json_entry(now - timedelta(seconds=50 - i * 5), "prod", "payment-service", "prod-pay-01", "info", None, "Payment authorized", {"app_version": "v2.4.0", "latency_ms": 210 + i * 10}))
            logs.append(make_json_entry(now - timedelta(seconds=48 - i * 5), "prod", "payment-service", "prod-pay-02", "info", None, "Payment authorized", {"app_version": "v2.4.0", "latency_ms": 195 + i * 12}))
        for i in range(6):
            logs.append(
                make_json_entry(
                    now - timedelta(seconds=30 - i * 4),
                    "prod",
                    "payment-service",
                    "prod-pay-03",
                    "error",
                    "PAY_GW_503",
                    "Canary release TLS handshake timeout with payment provider",
                    {"app_version": "v2.5.0", "latency_ms": 5300 + i * 110, "retry": {"attempt": 3, "is_final_attempt": True}},
                )
            )

    elif scenario == "capstone_inventory":
        # Capstone scenario: 4 prod INVENTORY_SYNC_FAIL on prod-inv-02, 3 prod legacy SHP_AUTH_401 on prod-ship-01, plus stg & non-final retry noise
        for i in range(4):
            logs.append(
                make_json_entry(
                    now - timedelta(seconds=40 - i * 5),
                    "prod",
                    "inventory-worker",
                    "prod-inv-02",
                    "error",
                    "INVENTORY_SYNC_FAIL",
                    f"Stock synchronization failed with warehouse DLQ overflow (seq={i+1})",
                    {"retry": {"attempt": 3, "is_final_attempt": True}},
                )
            )
        for i in range(3):
            logs.append(
                make_legacy_text_entry(
                    now - timedelta(seconds=25 - i * 4),
                    "ERROR",
                    "prod",
                    "prod-ship-01",
                    "FASTEXPRESS",
                    "SHP_AUTH_401",
                    290,
                    "Carrier API token unauthorized",
                )
            )
        logs.append(make_json_entry(now - timedelta(seconds=10), "prod", "inventory-worker", "prod-inv-01", "error", "INVENTORY_SYNC_FAIL", "Transient lock conflict; retry 1/3 scheduled", {"retry": {"attempt": 1, "is_final_attempt": False}}))
        logs.append(make_json_entry(now - timedelta(seconds=5), "stg", "inventory-worker", "stg-inv-01", "error", "DISK_USAGE_HIGH", "Staging disk threshold test", {"retry": {"attempt": 1, "is_final_attempt": True}}))

    return logs


def main():
    scenarios = [
        "mixed_baseline",
        "legacy_shipping",
        "burst_prod_error",
        "maint_downtime_test",
        "version_regression",
        "capstone_inventory",
    ]
    parser = argparse.ArgumentParser(description="指定シナリオの擬似ログを Datadog API へ送信します")
    parser.add_argument("--scenario", choices=scenarios, required=True, help="送信するログシナリオ")
    parser.add_argument("--env-file", default=".env", help=".env ファイルのパス")
    parser.add_argument("--dry-run", action="store_true", help="Datadogへ通信せず生成ログの内容だけを確認する")
    parser.add_argument("--save-jsonl", help="生成したログをローカルの .jsonl ファイルへ保存する（オフライン検証用）")
    args = parser.parse_args()

    logs = build_scenario(args.scenario)
    print(f"=== シナリオ '{args.scenario}' ログ生成: 計 {len(logs)} 件 ===")

    if args.save_jsonl:
        out_path = Path(args.save_jsonl)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("w", encoding="utf-8") as f:
            for item in logs:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")
        print(f"💾 ローカルJSONLへ保存しました -> {out_path}")

    if args.dry_run:
        print("\n[DRY-RUN] 先頭2件のペイロードプレビュー:")
        print(json.dumps(logs[:2], ensure_ascii=False, indent=2))
        print("\n✅ ドライラン完了（Datadog APIへの送信はスキップしました）。")
        return

    file_vars = load_env_file(Path(args.env_file))
    api_key = os.environ.get("DD_API_KEY") or file_vars.get("DD_API_KEY", "")
    raw_site = os.environ.get("DD_SITE") or file_vars.get("DD_SITE", "ap1.datadoghq.com")
    site = normalize_site(raw_site)

    if not api_key or api_key == "your_datadog_api_key_here":
        raise SystemExit("❌ DD_API_KEY が未設定です。.env を設定するか、オフライン検証時は `--dry-run --save-jsonl` を使用してください。")

    endpoint = f"https://http-intake.logs.{site}/api/v2/logs"
    req = urllib.request.Request(
        endpoint,
        data=json.dumps(logs).encode("utf-8"),
        headers={"Content-Type": "application/json", "DD-API-KEY": api_key},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            print(f"✅ Datadog ({site}) へ {len(logs)} 件のログを送信しました！ (HTTP {resp.status})")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise SystemExit(f"❌ HTTPエラー {e.code}: {body}")


if __name__ == "__main__":
    main()
