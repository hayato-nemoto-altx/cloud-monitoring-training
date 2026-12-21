#!/usr/bin/env python3
"""DatadogからエクスポートしたMonitor JSONの個人メールアドレス匿名化と監視設計チェックを行うツール"""
import argparse
import json
import re
from pathlib import Path

EMAIL_NOTIFY_RE = re.compile(r"@[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")


def main():
    parser = argparse.ArgumentParser(description="エクスポートしたDatadog Monitor JSONを匿名化・品質検証します")
    parser.add_argument("--file", required=True, help="検査対象の Monitor JSON ファイルパス")
    parser.add_argument("--sanitize", action="store_true", help="message内の個人メールアドレス通知(@user@domain)を安全なダミー宛先に置換して上書き保存する")
    args = parser.parse_args()

    path = Path(args.file)
    if not path.exists():
        raise SystemExit(f"❌ ファイルが見つかりません -> {path}")

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise SystemExit(f"❌ JSON構文エラー: {e}")

    msg = str(data.get("message", ""))
    found_emails = [
        e for e in EMAIL_NOTIFY_RE.findall(msg)
        if not e.endswith("@example.com")
    ]

    if args.sanitize and found_emails:
        data["message"] = EMAIL_NOTIFY_RE.sub("@ops-notify-placeholder@example.com", msg)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"🔒 個人メールアドレス {len(found_emails)} 件を '@ops-notify-placeholder@example.com' に匿名化して保存しました。")
        msg = data["message"]
        found_emails = []

    query = str(data.get("query", ""))
    mtype = str(data.get("type", ""))
    thresholds = data.get("options", {}).get("thresholds", {})

    checks = [
        ("Monitor種別がログ監視 (log alert) である", mtype == "log alert"),
        ("クエリに本番環境フィルタ (env:prod) が含まれている", "env:prod" in query),
        ("Multi Alert グルーピング (by {service... / host...}) が設定されている", "by {" in query or "by (" in query or ".by(" in query),
        ("Alert閾値 (thresholds.critical) が定義されている", "critical" in thresholds),
        ("通知文面に条件分岐タグ ({{#is_alert}}) が使われている", "{{#is_alert}}" in msg),
        ("生の個人メールアドレスが残っていない（Git公開安全性）", len(found_emails) == 0),
    ]

    print(f"=== Datadog Monitor JSON 品質チェック: {path.name} ===")
    print(f"モニター名: {data.get('name', '(未設定)')}")
    print(f"クエリ    : {query}\n")

    all_passed = True
    for label, ok in checks:
        icon = "✅" if ok else "⚠️"
        if not ok:
            all_passed = False
        print(f"  {icon} {label}")

    if found_emails:
        print(f"\n💡 ヒント: `--sanitize` オプションを付けて再実行すると、検出されたアドレス {found_emails} を自動でマスクできます。")

    if all_passed:
        print("\n🎉 すべての品質・セキュリティ基準をクリアしています！このままGitへコミット＆PR提出可能です（次巻Vol.3のTerraform化の題材としてもそのまま使えます）。")


if __name__ == "__main__":
    main()
