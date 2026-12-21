#!/usr/bin/env python3
"""擬似モニター判定シミュレータ：指定した監視条件で発報するか／未検知エラーがないかを検証するツール"""
import argparse
import json
from collections import Counter
from pathlib import Path


def match_prefix_or_exact(actual_val, expected_pattern):
    if actual_val is None:
        return False
    if expected_pattern.endswith("*"):
        return str(actual_val).startswith(expected_pattern[:-1])
    return str(actual_val) == expected_pattern


def main():
    parser = argparse.ArgumentParser(description="監視クエリ条件をシミュレートして未検知エラーを調査します")
    parser.add_argument("logfile", help="調査対象の .jsonl ファイル")
    parser.add_argument("--account", required=True, help="監視対象の account_tag（例: avalon）")
    parser.add_argument("--env", default="prd", help="監視対象の env（デフォルト: prd）")
    parser.add_argument("--status", default="error", help="監視対象の status（デフォルト: error）")
    parser.add_argument(
        "--require-event-object",
        help="event_object の一致条件（例: Critical_* ）。省略時は event_object を条件に含めない",
    )
    args = parser.parse_args()

    path = Path(args.logfile)
    records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

    # そもそもその案件・環境で発生していた全エラー（本来拾いたかった母集団）
    actual_errors = [
        r for r in records
        if r.get("account_tag") == args.account
        and r.get("env") == args.env
        and r.get("status") == args.status
    ]

    detected = []
    missed = []
    for r in actual_errors:
        if args.require_event_object:
            if match_prefix_or_exact(r.get("event_object"), args.require_event_object):
                detected.append(r)
            else:
                missed.append(r)
        else:
            detected.append(r)

    query_desc = f"account_tag:{args.account} AND env:{args.env} AND status:{args.status}"
    if args.require_event_object:
        query_desc += f" AND @event_object:{args.require_event_object}"

    print(f"=== 監視クエリ判定シミュレーション ===")
    print(f"対象ファイル : {path.name}")
    print(f"監視クエリ   : {query_desc}")
    print(f"実エラー総数 : {len(actual_errors)} 件")
    print(f"  ✅ アラート発報（検知成功）: {len(detected)} 件")
    print(f"  🚨 アラート未検知（見逃し）: {len(missed)} 件")

    if missed:
        print("\n--- 🚨 未検知となったイベント一覧 ---")
        alarm_counter = Counter()
        for r in missed:
            ts = r.get("timestamp", "-")
            alarm = r.get("alarm_name") or r.get("task_id") or "(不明)"
            has_key = "あり" if "event_object" in r else "キー自体が欠落"
            alarm_counter[alarm] += 1
            print(f"  ・{ts} | alarm/task={alarm} | event_object={has_key} | {r.get('message', '')}")

        print("\n--- 📊 未検知イベントの項目別集計（影響範囲レポート用） ---")
        for alarm_name, cnt in alarm_counter.most_common():
            print(f"  ・{alarm_name}: {cnt} 件")


if __name__ == "__main__":
    main()
