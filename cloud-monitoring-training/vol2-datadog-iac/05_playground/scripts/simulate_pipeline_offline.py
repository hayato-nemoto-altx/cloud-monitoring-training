#!/usr/bin/env python3
"""オフライン検証用：DatadogのGrokパース・標準属性リマップ・Reference Table結合・Multi Alert・Downtime静観をローカル再現するツール"""
import argparse
import csv
import json
import re
from collections import defaultdict
from pathlib import Path

GROK_LEGACY_RE = re.compile(
    r'^(?P<timestamp>\S+)\s+\[(?P<level>\w+)\]\s+svc=(?P<svc>\S+)\s+env=(?P<env>\w+)\s+'
    r'host=(?P<host>\S+)\s+carrier=(?P<carrier>\w+)\s+code=(?P<error_code>\S+)\s+'
    r'latency=(?P<latency_ms>\d+)ms\s+msg="(?P<msg>[^"]*)"$'
)

EXCLUDED_CODES = {"VALIDATION_ERROR", "COUPON_EXPIRED", "CARD_DECLINED_BY_USER"}


def load_reference_table(csv_path: Path) -> dict[str, dict]:
    table = {}
    if not csv_path.exists():
        return table
    with csv_path.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            table[row["error_code"]] = {
                "owner_team": row["owner_team"],
                "severity_tier": row["severity_tier"],
                "customer_impact": row["customer_impact"],
                "runbook_hint": row["runbook_hint"],
            }
    return table


def process_pipeline(raw_entry: dict, ref_table: dict[str, dict]) -> dict:
    doc = dict(raw_entry)
    # 1. Grok Parser for novamart-legacy unstructured text logs
    if doc.get("ddsource") == "novamart-legacy" and isinstance(doc.get("message"), str):
        m = GROK_LEGACY_RE.match(doc["message"].strip())
        if m:
            parsed = m.groupdict()
            parsed["latency_ms"] = int(parsed["latency_ms"])
            doc.update(parsed)
            # 2. Status & Service Remapper
            doc["status"] = parsed["level"].lower()
            doc["service"] = parsed["svc"]
            doc["message"] = parsed["msg"]

    # Standardize status/host
    if "status" not in doc and "level" in doc:
        doc["status"] = str(doc["level"]).lower()
    if "host" not in doc and "hostname" in doc:
        doc["host"] = doc["hostname"]

    # 3. Lookup Processor (Reference Table enrichment on error_code)
    code = doc.get("error_code")
    if code and code in ref_table:
        doc.update(ref_table[code])

    return doc


def matches_downtime(doc: dict, scope_expr: str | None) -> bool:
    if not scope_expr:
        return False
    if scope_expr == "*" or scope_expr.lower() == "all":
        return True
    if ":" in scope_expr:
        k, v = scope_expr.split(":", 1)
        return str(doc.get(k)) == v
    return False


def main():
    parser = argparse.ArgumentParser(description="Datadogパイプライン＆Multi Alertモニターのローカルシミュレータ")
    parser.add_argument("--logs", required=True, help="send_datadog_logs.py --save-jsonl で出力した .jsonl パス")
    parser.add_argument("--catalog", default="05_playground/sample_data/error_catalog.csv", help="Reference Table CSVパス")
    parser.add_argument("--alert-threshold", type=int, default=3, help="グループごとのAlert発報閾値（デフォルト: 3）")
    parser.add_argument("--downtime-scope", help="静観(Downtime)スコープ（例: host:prod-order-maint-01 ※ '*' 指定時は全体ミュート事故を再現）")
    parser.add_argument("--show-enriched", action="store_true", help="パイプライン通過後の整形・情報付与済みログを表示する")
    args = parser.parse_args()

    ref_table = load_reference_table(Path(args.catalog))
    raw_logs = [json.loads(line) for line in Path(args.logs).read_text(encoding="utf-8").splitlines() if line.strip()]
    enriched_logs = [process_pipeline(r, ref_table) for r in raw_logs]

    print(f"=== パイプライン処理完了: 計 {len(enriched_logs)} 件（マスターCSV登録コード数: {len(ref_table)}） ===")

    if args.show_enriched:
        print("\n--- 🔍 パイプライン＆Reference Table 付与結果 ---")
        for i, d in enumerate(enriched_logs, 1):
            print(
                f"  [{i:02d}] status={d.get('status')} | env={d.get('env')} | service={d.get('service')} | "
                f"host={d.get('host')} | code={d.get('error_code')} | team={d.get('owner_team', '-')} | hint={d.get('runbook_hint', '-')}"
            )

    # Multi-Alert evaluation: group by (service, host)
    grouped_hits = defaultdict(list)
    for d in enriched_logs:
        if d.get("env") != "prod" or d.get("status") != "error":
            continue
        if d.get("error_code") in EXCLUDED_CODES:
            continue
        retry_obj = d.get("retry")
        if isinstance(retry_obj, dict) and retry_obj.get("is_final_attempt") is False:
            continue
        grouped_hits[(d.get("service", "unknown"), d.get("host", "unknown"))].append(d)

    print(f"\n=== Multi Alert 判定結果 (by {{service,host}} / Alert >= {args.alert_threshold}件) ===")
    if not grouped_hits:
        print("  条件に一致する本番エラーログはありません（すべて OK）。")
        return

    for (svc, host), items in sorted(grouped_hits.items()):
        cnt = len(items)
        sample = items[-1]
        is_muted = matches_downtime(sample, args.downtime_scope)
        if cnt >= args.alert_threshold:
            if is_muted:
                print(f"  🔇 [MUTED by Downtime ({args.downtime_scope})] service:{svc}, host:{host} ({cnt}件 >= {args.alert_threshold}) -> 通知スキップ")
            else:
                print(
                    f"  🚨 [ALERT 発報!] service:{svc}, host:{host} ({cnt}件 >= {args.alert_threshold}) "
                    f"| 担当:{sample.get('owner_team', '未登録')} | 初動:{sample.get('runbook_hint', sample.get('message'))}"
                )
        else:
            print(f"  ⚠️ [WARNING] service:{svc}, host:{host} ({cnt}件 < {args.alert_threshold})")


if __name__ == "__main__":
    main()
