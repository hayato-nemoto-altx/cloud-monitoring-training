resource "datadog_monitor" "novamart_error_monitor" {
  name = "[NovaMart][${var.env}] {{service.name}} ({{host.name}}) 確定エラー監視 [IaC]"
  type = "log alert"

  query = "logs(\"source:(novamart-app OR novamart-legacy) env:${var.env} status:error -@error_code:(VALIDATION_ERROR OR COUPON_EXPIRED OR CARD_DECLINED_BY_USER) -@retry.is_final_attempt:false\").index(\"*\").rollup(\"count\").by(\"service,host\").last(\"5m\") >= ${var.alert_threshold}"

  message = <<-EOT
    {{#is_alert}}
    🚨【緊急障害】[${var.env}] {{service.name}} (ホスト: {{host.name}}) で確定エラーが多発しています（直近5分: {{value}} 件）。
    ・エラーコード: {{log.attributes.error_code}}
    ・担当チーム  : {{log.attributes.owner_team}}
    ・初動対応手順: {{log.attributes.runbook_hint}}
    1. 直近1時間以内のデプロイ・設定変更有無を確認してください
    2. Log Explorer で対象ホストの前後ログを確認してください
    {{/is_alert}}

    {{#is_warning}}
    ⚠️【予兆警告】[${var.env}] {{service.name}} (ホスト: {{host.name}}) で確定エラーが発生しました（{{value}} 件）。
    {{/is_warning}}

    {{#is_recovery}}
    ✅【復旧完了】[${var.env}] {{service.name}} (ホスト: {{host.name}}) のエラー発生が収束しました。
    {{/is_recovery}}

    通知先: ${var.notify_handle}
  EOT

  monitor_thresholds {
    critical = var.alert_threshold
    warning  = var.warning_threshold
  }

  enable_logs_sample = true
  notify_no_data     = false
  include_tags       = true

  tags = [
    "env:${var.env}",
    "service:novamart-core"
  ]
}

resource "datadog_monitor" "payment_latency_monitor" {
  name = "[NovaMart][${var.env}] payment-service 外部決済応答遅延監視 [IaC]"
  type = "log alert"

  query = "logs(\"source:novamart-app env:${var.env} service:payment-service @latency_ms:>3000\").index(\"*\").rollup(\"count\").by(\"host\").last(\"5m\") >= 3"

  message = <<-EOT
    {{#is_alert}}
    🚨【決済遅延】[${var.env}] payment-service ({{host.name}}) で 3,000ms 超えの遅延が5分間に {{value}} 件発生しています。
    1. 外部決済プロバイダーのステータスページを確認してください
    2. タイムアウト急増によるリトライ滞留がないか確認してください
    {{/is_alert}}
    通知先: ${var.notify_handle}
  EOT

  monitor_thresholds {
    critical = 3
    warning  = 1
  }

  enable_logs_sample = true
  notify_no_data     = false

  tags = [
    "env:${var.env}",
    "service:payment-service"
  ]
}
