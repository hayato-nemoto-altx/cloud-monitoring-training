#!/usr/bin/env python3
"""Terraform Datadog Provider 用の環境変数（DD_API_KEY / DD_APP_KEY / DD_HOST）とAPI権限を診断するツール"""
import argparse
import json
import os
import urllib.error
import urllib.request


def mask(val: str) -> str:
    if not val or val.startswith("your_datadog_"):
        return "(未設定)"
    if len(val) < 10:
        return "(短すぎます)"
    return f"{val[:4]}...{val[-4:]} (len={len(val)})"


def main():
    parser = argparse.ArgumentParser(description="Terraform 用 Datadog API/App Key の疎通を診断します")
    parser.add_argument("--dry-run", action="store_true", help="外部通信を行わず環境変数の形式のみチェックする")
    args = parser.parse_args()

    api_key = os.environ.get("DD_API_KEY", "")
    app_key = os.environ.get("DD_APP_KEY", "")
    dd_host = os.environ.get("DD_HOST", "https://api.ap1.datadoghq.com").rstrip("/")

    print("=== Terraform × Datadog 認証セルフチェック ===")
    print(f"DD_HOST    : {dd_host}")
    print(f"DD_API_KEY : {mask(api_key)}")
    print(f"DD_APP_KEY : {mask(app_key)}")

    if dd_host.endswith("/api"):
        raise SystemExit("❌ DD_HOST の末尾に '/api' が付いています。ドメイン名まで（例: https://api.ap1.datadoghq.com）に修正してください。")

    if args.dry_run:
        print("\n✅ [DRY-RUN] 環境変数フォーマットとエンドポイントURLの確認完了（通信スキップ）。")
        return

    if not api_key or api_key.startswith("your_datadog_") or not app_key or app_key.startswith("your_datadog_"):
        raise SystemExit(
            "\n❌ DD_API_KEY または DD_APP_KEY が環境変数に読み込まれていません。\n"
            "先に `source 05_playground/scripts/load_dd_env.sh` を実行してください。"
        )

    req1 = urllib.request.Request(
        f"{dd_host}/api/v1/validate",
        headers={"DD-API-KEY": api_key},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req1, timeout=15) as r1:
            body1 = json.loads(r1.read().decode("utf-8"))
            if not body1.get("valid"):
                raise SystemExit("❌ API Key が無効です。")
            print("\n  [1/2] ✅ API Key 認証OK (/api/v1/validate)")
    except urllib.error.HTTPError as e:
        raise SystemExit(f"\n❌ API Key 認証失敗 (HTTP {e.code}): DD_API_KEY または DD_HOST(リージョン) を確認してください。")
    except urllib.error.URLError as e:
        raise SystemExit(f"\n❌ ネットワーク接続エラー: {e.reason} (オフライン環境の場合は inspect_hcl_and_security.py 等をご利用ください)")

    req2 = urllib.request.Request(
        f"{dd_host}/api/v1/monitor?page_size=1",
        headers={"DD-API-KEY": api_key, "DD-APPLICATION-KEY": app_key},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req2, timeout=15) as r2:
            monitors = json.loads(r2.read().decode("utf-8"))
            cnt = len(monitors) if isinstance(monitors, list) else 0
            print(f"  [2/2] ✅ Application Key 認証＆モニター読み取り権限チェック成功！(取得テスト: {cnt}件)")
            print("\n🎉 `terraform init` / `terraform plan` を実行する準備が整いました！")
    except urllib.error.HTTPError as e:
        raise SystemExit(
            f"\n❌ Application Key 認証失敗 (HTTP {e.code}):\n"
            "  Organization Settings > Application Keys で発行したキーが DD_APP_KEY に設定されているか確認してください。"
        )


if __name__ == "__main__":
    main()
