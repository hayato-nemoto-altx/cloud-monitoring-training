# Vol.2 総仕上げミニ演習：NovaMart 本番マルチサービス監視の構築・エクスポート・IaC変数設計

## ミッション概要
Vol.2で学んだ **「Terraformの基本変数設計」** と **「Datadogでのパイプライン・Reference Table・Multi Alert・Downtime設計」** を組み合わせ、以下の3つの成果物を作成して Pull Request で提出してください。

---

## 成果物①：Datadog Monitor JSON のエクスポートと匿名化検査
- **配置先**：`vol2-datadog-iac/exports/novamart_prod_error_monitor.json`
- **要件**：
  1. Datadog上で NovaMart 本番環境（`env:prod`）の確定エラー（`status:error`）を監視する **Log Monitor** を構築する。
  2. ユーザー入力ミス（`VALIDATION_ERROR` 等）や自動リトライ途中（`@retry.is_final_attempt:false`）を除外し、**`service` と `host` による Multi Alert**（5分間で `>= 3` 件でAlert、`>= 1` 件でWarning）を設定する。
  3. 通知文面に `{{#is_alert}}` 条件分岐と、Reference Table で付与した担当チーム（`{{log.attributes.owner_team}}`）や初動ヒントを組み込む。
  4. `capstone_inventory` シナリオのログを流して発報を確認したあと、モニター画面右上の歯車アイコン（Settings）➔ **`Export`** からJSONを保存し、`sanitize_and_validate_monitor.py --sanitize` で個人メールアドレスのマスクと全6項目の品質チェックをパスさせる。
  - *(※オフライン環境の方は、同フォルダの `sample_exported_monitor_template.json` をコピーし、要件を満たすクエリ・閾値・通知テンプレートへ自力で編集して検証スクリプトをパスさせてください。)*

## 成果物②：Terraform 環境別設定への `inventory-worker` 追加
- **編集対象**：`vol2-datadog-iac/terraform_work/step2/`（第2コマで作成した作業フォルダ）内の `envs/stg.tfvars` および `envs/prod.tfvars`
- **要件**：
  - 両環境の `services` マップに **`inventory-worker`**（`owner_team = "inventory-app-team"`、`stg` は `warning_count = 3, timeout_limit_ms = 5000`、`prod` は `warning_count = 1, timeout_limit_ms = 3000`）を追加し、`terraform fmt` と `terraform validate` がエラーなく通ることを確認する（`.terraform/` や `.tfstate` は `.gitignore` によりコミットされません）。

## 成果物③：Vol.2 検証＆Downtime安全設計レポート
- **配置先**：`vol2-datadog-iac/reports/vol2_capstone_report.md`（雛形 `report_template.md` をコピーして記入）
- **要件**：
  - 構築した Log Pipeline のプロセッサ構成、Multi Alert 発報確認結果、および「`prod-inv-02` だけを2時間計画メンテナンスする際に本番全体を盲目にしない Downtime 設定パラメータ」を明記する。
