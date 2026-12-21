# 第7コマ：Vol.4 総合演習（在庫マート監視SQL・カスタムメトリクス定義・Terraform・変更手順書作成）（約45分）

全4巻（Vol.1〜Vol.4）のラストコマへようこそ！ここまでコツコツ積み上げてきたあなたの集大成です。

最終ミッションでは、NovaMartで新たに監視対象へ加わる **「倉庫別・在庫切れリスク集計業務」** に対して、**①SnowSQLでの監視クエリ作成 ➔ ②Datadog `custom_queries` マッピング追記 ➔ ③Terraformでのモニターコード実装 ➔ ④本番リリース作業手順書（Runbook）の作成** までを一気通貫で仕上げ、自動検証スクリプトとPRセルフレビューで `main` へマージします！

---

## 📂 総合演習の要件確認

VS Codeで以下の2ファイルを開いてゴールを確認してください。
1. **総合演習 要件定義書**：`05_playground/missions/vol4_capstone/mission_brief.md`
2. **本番リリース作業手順書（Runbook）テンプレート**：`05_playground/missions/vol4_capstone/runbook_template.md`

---

## Step 1. 作業用ブランチを作成し、対象テーブルのデータをSnowSQLで事前調査する

```bash
git checkout main
git pull origin main
git checkout -b feature/vol4-capstone-release
mkdir -p runbooks
cp 05_playground/missions/vol4_capstone/runbook_template.md runbooks/snowflake_stockout_monitor_release.md
```

まずは `MART.INVENTORY_SNAPSHOT` テーブルにどんなカラムとデータが入っているか、SnowSQL（またはローカル模擬DWH）で観察しましょう！

```bash
# オフライン模擬DWH（または snowsql -q）で確認
python3 05_playground/scripts/run_local_snowsql_sim.py   -q "SELECT WAREHOUSE_CODE, CATEGORY, COUNT(*) AS ITEM_CNT, SUM(CASE WHEN AVAILABLE_QTY <= 0 THEN 1 ELSE 0 END) AS STOCKOUT_CNT FROM MART.INVENTORY_SNAPSHOT GROUP BY WAREHOUSE_CODE, CATEGORY;"
```
倉庫（`WAREHOUSE_CODE`：`TOKYO_EAST` / `OSAKA_WEST`）と商品カテゴリ（`CATEGORY`）ごとに、在庫数が0以下になっている欠品アイテム数（`STOCKOUT_CNT`）が集計できる構造になっています。

---

## Step 2. 4つの成果物を順番に作成する

`mission_brief.md` の詳細仕様に沿って、以下の4ファイルを作成・更新します。

### ① 監視用SQLファイルの作成：`sql_work/warehouse_stockout_metrics.sql`
- `MART.INVENTORY_SNAPSHOT` から、`WAREHOUSE_CODE`（1列目：文字列タグ用）、`CATEGORY`（2列目：文字列タグ用）、欠品アイテム数 `STOCKOUT_ITEM_COUNT`（3列目：数値 `gauge` 用、`COALESCE(SUM(CASE WHEN AVAILABLE_QTY <= 0 THEN 1 ELSE 0 END), 0)`）の3列を集計するSQLを作成し、SnowSQLまたは `run_local_snowsql_sim.py -f` で動作確認します。

### ② Datadog カスタムクエリ定義の追記：`datadog_work/snowflake_custom_queries.yaml`
- 第5コマで作った `snowflake_custom_queries.yaml` に3つ目のクエリ定義を追加します。
- `metric_prefix: snowflake.novamart`、`collection_interval: 900` とし、`columns` に `warehouse_code`（`tag`）、`category`（`tag`）、`inventory.stockout_items`（`gauge`）の順でマッピングします。
- 保存後、`python3 05_playground/scripts/validate_custom_queries.py --config datadog_work/snowflake_custom_queries.yaml` でエラー0件＆メトリクス出力を確認します！

### ③ Terraform モニターの実装：`terraform_dwh/monitors_stockout.tf`
- サービス・機能別ファイル分割の原則に従い、新規ファイル `terraform_dwh/monitors_stockout.tf` を作成します。
- リソース名 `datadog_monitor "warehouse_stockout_alert"` とし、`avg(last_30m):avg:snowflake.novamart.inventory.stockout_items{env:${var.env}} by {warehouse_code,category} >= 5`（`critical = 5`, `warning = 2`）のMulti Alertモニターを実装します（`{{#is_alert}}` 初動手順と `tags` を含め、`cd terraform_dwh && terraform fmt` を実行）。

### ④ 本番リリース作業手順書（Runbook）の完成：`runbooks/snowflake_stockout_monitor_release.md`
- コピーした雛形を開き、本番環境へこのカスタムクエリとTerraformモニターを安全にリリースするための **「1. 事前状態確認（鍵・権限・`terraform plan` の `0 to destroy` 確認）」「2. 作業実施手順（SnowSQL事前検証 ➔ カスタムクエリ登録 ➔ Terraform本番 `apply`）」「3. 正常性確認（Metrics Explorer着信とモニター状態確認）」「4. 異常時の切り戻し基準・手順（Terraform障害やクレジット異常消費時の停止・`git revert` 手順）」「5. 事後処理（PRの即 `main` マージ確認）」** を具体的に記入します。

---

## Step 3. 総合自動検証スクリプトで全4成果物を一括テストする！

4つすべてが揃ったら、同梱の総合セルフチェッカーを実行します！

```bash
python3 05_playground/scripts/inspect_vol4_submission.py   --sql sql_work/warehouse_stockout_metrics.sql   --custom-queries datadog_work/snowflake_custom_queries.yaml   --tf-dir terraform_dwh   --runbook runbooks/snowflake_stockout_monitor_release.md
```

このスクリプトが以下をすべて自動で検査します。
- SQLの実行可否と返却カラム構造
- `custom_queries` YAMLのカラムマッピング整合・`collection_interval` コスト安全性
- Terraform HCLの構文・閾値整合・シークレット混入ゼロ
- リリース手順書（Runbook）の必須5セクション記述完了と秘密鍵（`.p8` / `.env`）の未混入

👉 **`🎉 Vol.4 総合演習の全検査項目をクリアしました！`** と表示されるまでブラッシュアップしましょう！

---

## Step 4. セルフレビュー＆セルフマージで全4巻を完走する！

1. コミット前に必ず `git status` を確認し、`.env` や `*.p8`、`*.tfstate` が追跡対象に出ていないことを自分の目で確かめます。
   ```bash
   git status
   git add sql_work/warehouse_stockout_metrics.sql            datadog_work/snowflake_custom_queries.yaml            terraform_dwh/monitors_stockout.tf            runbooks/snowflake_stockout_monitor_release.md
   git commit -m "Vol.4 総合演習：倉庫別欠品カスタムメトリクス監視一式と本番リリース手順書を追加"
   git push -u origin feature/vol4-capstone-release
   ```
2. GitHub上で Pull Request を作成し、**`Files changed`** タブで4ファイルの差分をセルフレビューしたうえで、自分で **`Merge pull request`** を押して `main` ブランチへマージします。
3. 最後に手元の `main` を最新化しましょう！
   ```bash
   git checkout main
   git pull origin main
   ```

---

## 🏆 全4巻（計31コマ）完全修了おめでとうございます！！

0からスタートして、あなたは今や以下のすべてを自分の手で設計・実装・検証できるエンジニアになりました。

- **Vol.1**：Git / GitHub でのブランチ・PR・コンフリクト解消と、AWSログ読解・誤報も検知漏れもないアラート設計
- **Vol.2**：Datadog でのログパイプライン（Grok / Remapper）、Reference Tables、Multi Alert、Downtime スコープ設計と Explorer 切り分け
- **Vol.3**：Terraform（Datadog Provider v4）による監視のコード化、`stg` 先行反映、GUIドリフト解消、ファイル分割と安全な切り戻し
- **Vol.4**：Airflow の DAG / Task 監視、Snowflake 最小権限＆RSAキーペア認証、**SnowSQL** による監視SQL開発、**Datadog カスタムクエリによるカスタムメトリクス取得**、および本番リリース手順書（Runbook）の作成

このリポジトリであなたが書いたコードと手順書は、これからの実務で迷ったときにいつでも立ち返れるあなた自身の技術資産です。本当にお疲れ様でした！
