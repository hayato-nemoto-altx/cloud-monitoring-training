# 第6コマ：Snowflakeカスタムメトリクス監視のTerraform実装とパイプライン波及整理（約35分）

第5コマでSnowflake内の「データ鮮度（`snowflake.novamart.freshness.delay_minutes`）」と「キュー滞留（`snowflake.novamart.ingest_queue.backlog_count`）」がDatadogのカスタムメトリクスとして取得できるようになりました。
第6コマでは、Vol.3で学んだ **Terraform（Datadog Provider v4）** を使ってカスタムメトリクス用の **Metric Monitor（Multi Alert）** を実装し、あわせて「上流Airflowと下流DWHのアラート役割分担」を整理します！

---

## Step 1. カスタムメトリクス監視用の Terraform コードを準備する

作業ブランチを切り、スターターHCLを `terraform_dwh/` にコピーします。

```bash
git checkout main
git pull origin main
git checkout -b feature/vol4-custom-metric-terraform

mkdir -p terraform_dwh
cp -r 05_playground/terraform_starter/* terraform_dwh/
```

VS Codeで **`terraform_dwh/monitors_snowflake.tf`** を開いて中身を確認しましょう。

```hcl
resource "datadog_monitor" "mart_freshness_delay" {
  name = "[NovaMart][${var.env}] Snowflake マートデータ鮮度遅延監視 ({{table_name.name}}) [IaC]"
  type = "query alert"

  # 15分間隔で収集されるカスタムメトリクスのため、過去30分間(last_30m)の平均値でテーブル別に判定
  query = "avg(last_30m):avg:snowflake.novamart.freshness.delay_minutes{env:${var.env}} by {table_schema,table_name} >= ${var.freshness_critical_min}"

  message = <<-EOT
    {{#is_alert}}
    🚨【データ鮮度遅延】[${var.env}] Snowflake テーブル {{table_schema.name}}.{{table_name.name}} の最終更新から {{value}} 分が経過しています（許容上限: ${var.freshness_critical_min} 分）。
    ■ 下流影響: 経営・店舗向けBIダッシュボードの数値が古い状態で表示されています。
    【初動対応ステップ】
    1. 上流の Airflow DAG (novamart_daily_mart_etl) が失敗またはスケジューラ停止していないか確認してください
    2. SnowSQL で OPS.BATCH_RUN_LOG を検索し、直近のロードエラー有無を確認してください
    {{/is_alert}}

    {{#is_warning}}
    ⚠️【鮮度遅延予兆】[${var.env}] {{table_schema.name}}.{{table_name.name}} の最終更新から {{value}} 分経過しています。
    {{/is_warning}}

    {{#is_recovery}}
    ✅【鮮度回復】[${var.env}] {{table_schema.name}}.{{table_name.name}} のデータ更新が確認されました。
    {{/is_recovery}}

    通知先: ${var.notify_handle}
  EOT

  monitor_thresholds {
    critical = var.freshness_critical_min
    warning  = var.freshness_warning_min
  }

  # マスター系の常時存在するテーブル群のため、メトリクス途絶（接続鍵期限切れ等）も検知できるよう notify_no_data を有効化
  notify_no_data    = true
  no_data_timeframe = 60

  tags = [
    "env:${var.env}",
    "service:snowflake-dwh",
    "layer:mart"
  ]
}
```

### 🔍 カスタムメトリクスを Terraform 監視するときの2つの勘所
1. **収集間隔（`collection_interval`）より長い評価ウィンドウ（`last_30m` 等）を取る**：第5コマでカスタムクエリの実行間隔を `900秒（15分）` に設定したため、もしモニター側のクエリを `last_5m`（直近5分）にしてしまうと、データポイントが1つも入らない時間帯が生まれて誤動作します。**収集間隔の2倍以上（`last_30m` 〜 `last_1h`）** を指定するのがセオリーです。
2. **`by {table_schema,table_name}` による Multi Alert**：SQL1本（`UNION ALL`）で複数テーブルの鮮度をまとめて送っているため、`by {table_schema,table_name}` でグルーピングするだけで、テーブルが増えたときもモニターを増やさず個別に発報できます。

---

## Step 2. 「エラーキュー滞留監視モニター」を1つ追加実装する

`terraform_dwh/monitors_snowflake.tf` の末尾に、第5コマの2本目のカスタムクエリ（`snowflake.novamart.ingest_queue.backlog_count`）を監視する2つ目の `datadog_monitor` リソース **`ingest_error_backlog`** を追記してみましょう！

- **検知したい条件**：`env:${var.env}` かつ **`ingest_status:ERROR`** の滞留件数が、`source_channel` ごとに直近30分平均で **`>= ${var.error_backlog_critical}`**（デフォルト `10` 件）に達したら発報。
- **注意点**：エラーが0件の正常時はSQLが `ERROR` 行を返さないため、こちらは **`notify_no_data = false`** にします！

```hcl
resource "datadog_monitor" "ingest_error_backlog" {
  name = "[NovaMart][${var.env}] Snowflake 注文取り込みエラー滞留監視 ({{source_channel.name}}) [IaC]"
  type = "query alert"

  query = "avg(last_30m):avg:snowflake.novamart.ingest_queue.backlog_count{env:${var.env},ingest_status:ERROR} by {source_channel} >= ${var.error_backlog_critical}"

  message = <<-EOT
    {{#is_alert}}
    🚨【取り込みエラー滞留】[${var.env}] 販売チャネル {{source_channel.name}} の注文キューで ERROR 状態のレコードが {{value}} 件滞留しています。
    【初動対応ステップ】
    1. SnowSQL で RAW.ORDER_INGEST_QUEUE の ERROR レコード詳細を確認してください
    2. スキーマ変更や不正データ混入有無を切り分け、再取り込み手順を実行してください
    {{/is_alert}}
    通知先: ${var.notify_handle}
  EOT

  monitor_thresholds {
    critical = var.error_backlog_critical
    warning  = var.error_backlog_warning
  }

  notify_no_data = false

  tags = [
    "env:${var.env}",
    "service:snowflake-dwh",
    "layer:raw"
  ]
}
```

---

## Step 3. 整形・構文検証を通してセルフレビュー＆マージする

```bash
cd terraform_dwh
terraform fmt
cd ..

# Vol.3 と同等のHCL＆セキュリティ検査を含む Vol.4 検証ツールでチェック
python3 05_playground/scripts/inspect_vol4_submission.py --tf-dir terraform_dwh
```
`✅ Terraform HCL 検査クリア` と表示されたらコミット＆プッシュし、GitHub上でPRの `Files changed` をセルフレビューして `main` へマージします。

```bash
git status
git add terraform_dwh
git commit -m "Vol.4 第6コマ：Snowflake鮮度遅延およびエラー滞留カスタムメトリクスのTerraform監視を実装"
git push -u origin feature/vol4-custom-metric-terraform
```
（※PRマージ後、`git checkout main && git pull origin main` で最新化しておきます。）

---

## 🌟 チャレンジ課題：上流と下流の「波及」を整理しよう

もし深夜02:00に **上流の Airflow Task（`load_inventory_snowflake_raw`）が失敗** すると、02:00の時点で第1コマの「Airflow Task失敗アラート」が鳴り、さらに数時間放置されると第6コマの「Snowflake `INVENTORY_SNAPSHOT` データ鮮度遅延アラート」も鳴ります。
なぜ一見2重に見えるこの両方を用意しておく価値があるのか（「①原因箇所の即座の特定＝Airflow監視」と「②スケジューラ無言停止や空ファイル取り込みなど、ジョブ成功扱いのままデータが古くなるサイレント障害の検知＝DWH鮮度監視」の補完関係）を自分の言葉で説明できるようにしておきましょう！

さあ、次はいよいよ全4巻・計31コマの集大成となる **第7コマ（総合演習）** です！
