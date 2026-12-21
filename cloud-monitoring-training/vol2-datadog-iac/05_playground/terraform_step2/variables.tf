variable "env" {
  description = "デプロイ対象の環境名（stg または prod）"
  type        = string

  validation {
    condition     = contains(["stg", "prod"], var.env)
    error_message = "env には "stg" または "prod" を指定してください。"
  }
}

variable "notify_channel" {
  description = "アラート通知先のチャットチャンネル名"
  type        = string
}

variable "alert_threshold" {
  description = "5分間あたりのエラー発報閾値（件数）"
  type        = number
  default     = 3
}

variable "services" {
  description = "監視対象サービスごとの個別パラメータ"
  type = map(object({
    owner_team       = string
    warning_count    = number
    timeout_limit_ms = number
  }))
}
