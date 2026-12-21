#!/usr/bin/env python3
"""JSONL形式のクラウド・アプリログを集計・検索するツール（標準ライブラリのみ使用）"""
import argparse
import json
from collections import Counter
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="JSONLログの中身を集計・フィルタリングします")
    parser.add_argument("logfile", help="読み込む .jsonl ファイルのパス")
    parser.add_argument("--env", help="env で絞り込み（例: prod, stg, dev）")
    parser.add_argument("--service", help="service で絞り込み（例: order-api, payment-service）")
    parser.add_argument("--level", help="level で絞り込み（例: error, warn, info）")
    parser.add_argument("--source", help="source で絞り込み（例: aws.lambda, aws.cloudwatch, app.log）")
    parser.add_argument("--show-records", action="store_true", help="一致したログの明細を表示する")
    args = parser.parse_args()

    path = Path(args.logfile)
    if not path.exists():
        raise SystemExit(f"エラー: ファイルが見つかりません -> {path}")

    records = []
    with path.open("r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise SystemExit(f"JSON構文エラー ({line_no}行目): {e}")

    filtered = []
    for r in records:
        if args.env and r.get("env") != args.env:
            continue
        if args.service and r.get("service") != args.service:
            continue
        if args.level and r.get("level") != args.level:
            continue
        if args.source and r.get("source") != args.source:
            continue
        filtered.append(r)

    print(f"=== ログ集計結果: {path.name} ===")
    print(f"全レコード数: {len(records)} 件 / 条件一致: {len(filtered)} 件")

    by_env = Counter(r.get("env", "(なし)") for r in filtered)
    by_svc = Counter(r.get("service", "(なし)") for r in filtered)
    by_lvl = Counter(r.get("level", "(なし)") for r in filtered)
    by_src = Counter(r.get("source", "(なし)") for r in filtered)

    print("\n[env 別件数]    :", dict(by_env))
    print("[service 別件数]:", dict(by_svc))
    print("[level 別件数]  :", dict(by_lvl))
    print("[source 別件数] :", dict(by_src))

    if args.show_records:
        print("\n--- 一致したログ明細 ---")
        for i, r in enumerate(filtered, 1):
            ts = r.get("timestamp", "-")
            env = r.get("env", "-")
            svc = r.get("service", "-")
            lvl = r.get("level", "-")
            code = r.get("error_code") if r.get("error_code") is not None else "(なし)"
            msg = r.get("message", "")
            print(f"[{i:02d}] {ts} | {env:4s} | {svc:18s} | {lvl:5s} | code={code} | {msg}")


if __name__ == "__main__":
    main()
