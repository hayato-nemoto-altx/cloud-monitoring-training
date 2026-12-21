locals {
  title_prefix = var.env == "prod" ? "[CRITICAL][prod]" : "[TEST][stg]"
  common_tags  = ["project:novamart", "env:${var.env}", "managed_by:terraform"]
}

# 1. インプレース更新（~ update in-place）と再作成（-/+ replace）の違いを観察するための標準リソース
resource "terraform_data" "monitor_registry" {
  for_each = var.services

  # 環境名（env）が変わったときだけリソースを再作成（-/+）するトリガー
  triggers_replace = [var.env]

  # 閾値や通知先だけの変更なら、IDを維持したままその場更新（~）される
  input = {
    monitor_title   = "${local.title_prefix} ${each.key} エラー監視"
    service         = each.key
    env             = var.env
    owner_team      = each.value.owner_team
    warning_count   = each.value.warning_count
    alert_threshold = var.alert_threshold
    notify_channel  = var.notify_channel
    tags            = local.common_tags
  }
}

# 2. 実際に目で見て確認できるJSON設定ファイルの自動生成
resource "local_file" "monitor_json" {
  for_each = var.services

  filename = "${path.module}/generated/${var.env}_${each.key}_monitor.json"
  content  = jsonencode(terraform_data.monitor_registry[each.key].output)
}
