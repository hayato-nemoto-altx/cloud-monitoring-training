resource "local_file" "order_monitor_spec" {
  filename = "${path.module}/generated/order_api_monitor.json"

  content = jsonencode({
    monitor_name   = "[CRITICAL][prod] order-api 本番確定エラー監視"
    service        = "order-api"
    env            = "prod"
    alert_count    = 3
    window_minutes = 5
    notify_channel = "#alert-novamart-order"
  })
}
