#!/usr/bin/env python3
"""監視ルールJSONの通知テンプレートにテストイベントを差し込み、チャット通知の見た目と品質を検査するツール"""
import argparse
import json
import re
from pathlib import Path

PLACEHOLDER_RE = re.compile(r"\{\{\s*([a-zA-Z0-9_]+)\s*\}\}")


def render_template(template_str: str, event: dict):
    unknown_keys = []

    def replacer(match):
        key = match.group(1)
        if key not in event:
            unknown_keys.append(key)
            return f"{{{{{key}}}}}"
        val = event[key]
        return "N/A" if val is None else str(val)

    rendered = PLACEHOLDER_RE.sub(replacer, template_str)
    return rendered, unknown_keys


def main():
    parser = argparse.ArgumentParser(description="アラート通知文面のプレビューと品質チェックを行います")
    parser.add_argument("--rule", required=True, help="監視ルールJSONのパス")
    parser.add_argument("--event", required=True, help="差し込む単一イベントJSONのパス")
    args = parser.parse_args()

    rule = json.loads(Path(args.rule).read_text(encoding="utf-8"))
    event = json.loads(Path(args.event).read_text(encoding="utf-8"))

    title_tpl = rule.get("title_template", "")
    body_tpl = rule.get("body_template", "")

    title, unk_title = render_template(title_tpl, event)
    body, unk_body = render_template(body_tpl, event)
    unknowns = sorted(set(unk_title + unk_body))

    print("==========================================")
    print(f"📢 送信先チャンネル: {rule.get('notify_channel', '(未設定)')}")
    print(f"📌 件名: {title}")
    print("------------------------------------------")
    print(body)
    print("==========================================\n")

    print("=== 通知テンプレート品質チェック ===")
    if unknowns:
        print(f"  ❌ 未展開の変数があります（スペルミス注意）: {unknowns}")
    else:
        print("  ✅ 変数展開チェック: すべての {{変数}} が正常に展開されました")

    combined_tpl = title_tpl + "\n" + body_tpl
    checks = [
        ("環境名 ({{env}}) の明記", "{{env}}" in combined_tpl),
        ("サービス名 ({{service}}) の明記", "{{service}}" in combined_tpl),
        ("対象ホスト/関数 ({{host}}) の明記", "{{host}}" in combined_tpl),
        ("エラー詳細 ({{message}}) の明記", "{{message}}" in combined_tpl),
        ("初動対応・確認ポイントの案内", any(k in combined_tpl for k in ["初動", "手順", "Runbook", "1.", "①"])),
    ]
    all_ok = len(unknowns) == 0
    for label, ok in checks:
        mark = "✅" if ok else "⚠️"
        if not ok:
            all_ok = False
        print(f"  {mark} {label}")

    if all_ok:
        print("\n🎉 受け手が迷わず30秒で初動に入れる素晴らしい通知テンプレートです！")


if __name__ == "__main__":
    main()
