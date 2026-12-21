# ⚠️ 第7コマ改修用サンプル：Provider v3時代の古い記法や設定ミスが3箇所潜んでいます！
resource "datadog_monitor" "order_legacy_monitor" {
  name   = "[NovaMart][${var.env}] order-api DB接続エラー監視 [IaC]"
  type   = "log alert"
  locked = true

  query = "logs(\"source:novamart-app env:${var.env} service:order-api @error_code:DB_CONNECTION_TIMEOUT\").index(\"*\").rollup(\"count\").by(\"host\").last(\"5m\") >= 3"

  message = <<-EOT
    {{#is_alert}}
    🚨 order-api ({{host.name}}) で DB接続タイムアウトが多発しています！
    参考Grok抽出元フォーマット: %{word:level} (← ※この行がTerraformのテンプレート構文と衝突しています！)
    1. RDS の CPU・コネクション数を確認してください
    {{/is_alert}}
    通知先: ${var.notify_handle}
  EOT

  monitor_thresholds {
    critical = 5
    warning  = 1
  }

  tags = [
    "env:${var.env}",
    "service:order-api"
  ]
}
