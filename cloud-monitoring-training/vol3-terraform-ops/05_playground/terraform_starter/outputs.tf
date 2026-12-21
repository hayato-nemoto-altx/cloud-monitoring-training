output "error_monitor_id" {
  description = "作成されたマルチサービス確定エラー監視のMonitor ID"
  value       = datadog_monitor.novamart_error_monitor.id
}

output "payment_latency_monitor_id" {
  description = "作成された決済応答遅延監視のMonitor ID"
  value       = datadog_monitor.payment_latency_monitor.id
}
