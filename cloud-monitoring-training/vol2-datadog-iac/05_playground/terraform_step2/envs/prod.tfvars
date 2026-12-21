env             = "prod"
notify_channel  = "#alert-novamart-prod-critical"
alert_threshold = 3

services = {
  "order-api" = {
    owner_team       = "order-app-team"
    warning_count    = 1
    timeout_limit_ms = 3000
  }
  "payment-service" = {
    owner_team       = "payment-sre-team"
    warning_count    = 1
    timeout_limit_ms = 10000
  }
  "shipping-gateway" = {
    owner_team       = "logistics-ops-team"
    warning_count    = 2
    timeout_limit_ms = 4000
  }
}
