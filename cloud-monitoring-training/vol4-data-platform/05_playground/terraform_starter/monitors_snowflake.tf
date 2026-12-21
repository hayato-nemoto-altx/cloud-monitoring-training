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
