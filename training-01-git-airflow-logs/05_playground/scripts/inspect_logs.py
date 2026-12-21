#!/usr/bin/env python3
"""JSONL形式のイベントログを集計・フィルタリングして観察する練習ツール（標準ライブラリのみ使用）"""
import argparse
import json
from collections import Counter
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="JSONLログの中身を集計・検索します")
    parser.add_argument("logfile", help="読み込む .jsonl ファイルのパス")
    parser.add_argument("--account", help="account_tag で絞り込み（例: avalon, hubble, hakuryuu）")
    parser.add_argument("--env", help="env で絞り込み（例: prd, stg）")
    parser.add_argument("--status", help="status で絞り込み（例: error, warn, info）")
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
        if args.account and r.get("account_tag") != args.account:
            continue
        if args.env and r.get("env") != args.env:
            continue
        if args.status and r.get("status") != args.status:
            continue
        filtered.append(r)

    print(f"=== ログ集計結果: {path.name} ===")
    print(f"全レコード数: {len(records)} 件 / 条件一致: {len(filtered)} 件")

    by_acc = Counter(r.get("account_tag", "(なし)") for r in filtered)
    by_env = Counter(r.get("env", "(なし)") for r in filtered)
    by_st = Counter(r.get("status", "(なし)") for r in filtered)
    key_presence = Counter(k for r in filtered for k in r.keys())

    print("\n[account_tag 別件数]:", dict(by_acc))
    print("[env 別件数]        :", dict(by_env))
    print("[status 別件数]     :", dict(by_st))
    print("[キーの出現回数]    :", dict(key_presence))

    if args.show_records:
        print("\n--- 一致したログ明細 ---")
        for i, r in enumerate(filtered, 1):
            ts = r.get("timestamp", "-")
            acc = r.get("account_tag", "-")
            env = r.get("env", "-")
            st = r.get("status", "-")
            obj = r.get("event_object", "⚠️(キー欠落!)")
            msg = r.get("message", "")
            print(f"[{i:02d}] {ts} | {acc}({env}) | {st:5s} | event_object={obj} | {msg}")


if __name__ == "__main__":
    main()
