# Vol.3 総仕上げミニ演習：サービス別ファイル分割・本番ドリフト監査・セキュアIaC提出

## ミッション概要
NovaMartの本番監視リポジトリ（`vol3-terraform-ops/terraform_ops/`）をチームで安全に共同開発できる体制へ仕上げます。以下の **3つのタスク** を実施し、静的セキュリティ＆HCL検査をすべてパスさせた状態で Pull Request を提出してください。

---

## タスク1：サービス別ファイル分割による新モニター追加（コンフリクト予防設計）
既存の `monitors.tf`（または分割後のファイル群）を汚さず、在庫ワーカー用の専用ファイル **`terraform_ops/monitors_inventory.tf`** を新規作成し、以下の仕様の `datadog_monitor`（リソース名：`inventory_dlq_monitor`）を実装してください。

- **モニター名（`name`）**：`"[NovaMart][${var.env}] inventory-worker 在庫同期エラー監視 [IaC]"`
- **種別（`type`）**：`"log alert"`
- **クエリ（`query`）**：`source:novamart-app`、`env:${var.env}`、`service:inventory-worker`、`@error_code:INVENTORY_SYNC_FAIL`、`-@retry.is_final_attempt:false` を条件とし、`host` ごとに5分間カウント（`.by("host").last("5m")`）して **`>= ${var.alert_threshold}`** で発報させること。
- **閾値（`monitor_thresholds`）**：`critical = var.alert_threshold`、`warning = var.warning_threshold`（クエリ末尾と必ず一致させること！）
- **通知文面（`message`）**：`{{#is_alert}}` ブロックと初動手順、`${var.notify_handle}` を含めること（個人メールアドレスやAPIキーは絶対に直書きしないこと）。
- **タグ（`tags`）**：`"env:${var.env}"` と `"service:inventory-worker"` を付与すること。

---

## タスク2：本番ドリフト監査スナップショットの診断と処置方針の策定
同フォルダにある **`prod_live_audit_snapshot.json`** は、今朝の本番（`prod`）Datadog環境と現在のコードを突き合わせた監査データです。
`simulate_drift_and_plan.py` を使って `envs/prod.tfvars` 適用時の差分を確認し、検出されたドリフトの原因と「処方箋A（コード正で上書き復旧）／処方箋B（コード側へ取り込み）」のどちらで対処すべきかをレポートにまとめてください。

---

## タスク3：静的リンター・`terraform fmt / validate` の完全クリアと PR 提出
1. `terraform fmt -recursive`（および利用可能な環境では `terraform validate` / `terraform plan`）を実行する。
2. **`python3 05_playground/scripts/inspect_hcl_and_security.py --dir terraform_ops`** を実行し、エラー・警告が **0件（`🎉 すべての静的チェックをパスしました！`）** になることを確認する。
3. `reports/vol3_capstone_report.md` を記入し、`git status` で `.env` や `.tfstate` が一切含まれていないことを指差し確認してから Pull Request を作成する。
