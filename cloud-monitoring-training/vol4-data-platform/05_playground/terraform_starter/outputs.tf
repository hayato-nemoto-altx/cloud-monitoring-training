output "mart_freshness_monitor_id" {
  description = "Snowflake マートデータ鮮度遅延監視の Monitor ID"
  value       = datadog_monitor.mart_freshness_delay.id
}
