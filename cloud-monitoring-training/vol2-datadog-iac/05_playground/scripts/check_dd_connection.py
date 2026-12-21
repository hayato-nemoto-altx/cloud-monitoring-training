#!/usr/bin/env python3
"""Datadog HTTP Logs Intake API v2 への疎通確認ツール（標準ライブラリのみ使用）"""
import argparse
import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone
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


def main():
    parser = argparse.ArgumentParser(description="Datadog Logs API への接続設定(.env)を確認します")
    parser.add_argument("--env-file", default=".env", help="読み込む .env ファイルのパス（デフォルト: .env）")
    parser.add_argument("--dry-run", action="store_true", help="通信を行わずエンドポイントと設定値の形式のみ検査する")
    args = parser.parse_args()

    file_vars = load_env_file(Path(args.env_file))
    api_key = os.environ.get("DD_API_KEY") or file_vars.get("DD_API_KEY", "")
    raw_site = os.environ.get("DD_SITE") or file_vars.get("DD_SITE", "ap1.datadoghq.com")
    site = normalize_site(raw_site)

    if raw_site and site != raw_site.strip():
        print(f"💡 補足: DD_SITE '{raw_site}' を API ドメイン '{site}' に自動補正しました。")

    endpoint = f"https://http-intake.logs.{site}/api/v2/logs"
    masked_key = f"{api_key[:4]}...{api_key[-4:]}" if len(api_key) >= 10 else "(未設定または短すぎます)"

    print("=== Datadog API 接続セルフチェック ===")
    print(f"参照ファイル : {args.env_file}")
    print(f"DD_SITE      : {site}")
    print(f"送信先URL    : {endpoint}")
    print(f"DD_API_KEY   : {masked_key}")

    if not api_key or api_key == "your_datadog_api_key_here":
        if args.dry_run:
            print("\n[DRY-RUN] APIキーは未設定ですが、スクリプトの動作とURL組み立ては正常です。")
            return
        raise SystemExit(
            "\n❌ エラー: DD_API_KEY が設定されていません。\n"
            "05_playground/.env.example を vol2-datadog-iac/.env にコピーし、自分の API Key を記入してください。"
        )

    payload = [
        {
            "ddsource": "novamart-app",
            "ddtags": "env:dev,project:novamart,check:connection",
            "hostname": "local-training-pc",
            "service": "novamart-connection-check",
            "status": "info",
            "message": json.dumps({
                "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "env": "dev",
                "service": "novamart-connection-check",
                "level": "info",
                "message": "Hello Datadog! Vol.2 API connection check succeeded.",
            }, ensure_ascii=False),
        }
    ]

    if args.dry_run:
        print("\n[DRY-RUN] 送信予定ペイロード:")
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        print("\n✅ ドライラン完了（外部通信は行っていません）。")
        return

    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "DD-API-KEY": api_key,
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            print(f"\n✅ 送信成功！ HTTPステータス: {resp.status} (Accepted)")
            print("1〜2分後に Datadog の [Logs > Explorer] を開き、`service:novamart-connection-check` で検索してみてください！")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        print(f"\n❌ HTTPエラー: {e.code} {e.reason}")
        print(f"応答詳細: {body}")
        if e.code == 403:
            print(
                "\n💡 403 Forbidden の主な原因:\n"
                "  1. DD_SITE がアカウントのリージョンと違っている（ブラウザURLが ap1 / us5 / us3 / app のどれか確認！）\n"
                "  2. API Key ではなく Application Key を貼っている（Organization Settings > API Keys を確認！）"
            )
        raise SystemExit(1)
    except urllib.error.URLError as e:
        print(f"\n❌ ネットワーク接続エラー: {e.reason}")
        print("社内プロキシ等で外部通信が制限されている場合は、`--dry-run` および `simulate_pipeline_offline.py` で学習を進められます。")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
