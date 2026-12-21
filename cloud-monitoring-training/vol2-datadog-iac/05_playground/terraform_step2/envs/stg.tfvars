env             = "stg"
notify_channel  = "#alert-novamart-stg-sandbox"
alert_threshold = 5

services = {
  "order-api" = {
    owner_team       = "order-app-team"
    warning_count    = 3
    timeout_limit_ms = 5000
  }
  "payment-service" = {
    owner_team       = "payment-sre-team"
    warning_count    = 3
    timeout_limit_ms = 15000
  }
}
