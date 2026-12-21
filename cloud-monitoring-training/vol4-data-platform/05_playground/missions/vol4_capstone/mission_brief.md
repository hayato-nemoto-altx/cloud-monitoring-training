# Vol.4 総合演習：倉庫別・在庫切れリスク（欠品アイテム数）カスタムメトリクス監視と本番リリース手順書

## ミッション背景
NovaMartの物流・店舗運営チームから「特定の倉庫・商品カテゴリで在庫切れ（`AVAILABLE_QTY <= 0`）のSKU数が急増した際に、BIダッシュボードを見る前にアラートで気づけるようにしたい」という要望が上がりました。

これまで学んだ **SnowSQL・Datadog `custom_queries`・Terraform（HCL）・変更管理手順書（Runbook）** の4つを組み合わせて実装し、同梱の自動検証スクリプトと Pull Request セルフレビューで `main` ブランチへリリースしてください。

---

## 作成・更新する4つの成果物と仕様

### 成果物①：監視用 SQL ファイル
- **ファイルパス**：`sql_work/warehouse_stockout_metrics.sql`
- **仕様**：
  1. `MART.INVENTORY_SNAPSHOT` テーブルを集計し、以下の **3列** をこの順番で返すこと（`SELECT *` は使用禁止）。
     - 1列目：`WAREHOUSE_CODE`（倉庫コード ➔ タグ用文字列）
     - 2列目：`CATEGORY`（商品カテゴリ ➔ タグ用文字列）
     - 3列目：`STOCKOUT_ITEM_COUNT`（`AVAILABLE_QTY <= 0` の件数。`COALESCE(SUM(CASE WHEN AVAILABLE_QTY <= 0 THEN 1 ELSE 0 END), 0)` でNULLを防止した数値）
  2. `GROUP BY WAREHOUSE_CODE, CATEGORY` で集約すること（個別の `SKU_CODE` をタグに含めて高カーディナリティを起こさないこと）。

### 成果物②：Datadog カスタムクエリ設定の追記
- **ファイルパス**：`datadog_work/snowflake_custom_queries.yaml`
- **仕様**：
  - 第5コマで作成した2本のクエリ定義の下に、3つ目のエントリを追加する。
  - `metric_prefix: snowflake.novamart`、`collection_interval: 900`（15分間隔）とする。
  - `columns` はSQLの3列と順番・型を一致させ、`warehouse_code`（`type: tag`）、`category`（`type: tag`）、`inventory.stockout_items`（`type: gauge`）とする。
  - `tags` に `env:prod` と `dwh:novamart` を付与する。

### 成果物③：Terraform カスタムメトリクス監視コード
- **ファイルパス**：`terraform_dwh/monitors_stockout.tf`（既存ファイルと分離して新規作成）
- **仕様**：
  - リソース定義：`resource "datadog_monitor" "warehouse_stockout_alert"`
  - `type = "query alert"`
  - `query`：`avg(last_30m):avg:snowflake.novamart.inventory.stockout_items{env:${var.env}} by {warehouse_code,category} >= 5`
  - `monitor_thresholds`：`critical = 5`、`warning = 2`（クエリ末尾の閾値と一致させること）
  - `message`：`{{#is_alert}}` 条件分岐と初動確認手順、`${var.notify_handle}` を含めること（APIキーや個人メールアドレスの直書き厳禁）
  - `tags`：`"env:${var.env}"` と `"service:snowflake-dwh"` を含めること

### 成果物④：本番リリース作業手順書（Runbook）
- **ファイルパス**：`runbooks/snowflake_stockout_monitor_release.md`（`runbook_template.md` をコピーして記入）
- **仕様**：
  - テンプレート内の `TODO` 箇所をすべて自分の言葉で具体的に記入し、全5セクション（1.事前状態確認 ／ 2.作業実施手順 ／ 3.正常性確認 ／ 4.異常時の切り戻し基準・手順 ／ 5.事後処理）を完成させること。
