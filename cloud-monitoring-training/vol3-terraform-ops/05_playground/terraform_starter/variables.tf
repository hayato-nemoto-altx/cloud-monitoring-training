variable "env" {
  description = "対象環境名（stg または prod）"
  type        = string

  validation {
    condition     = contains(["stg", "prod"], var.env)
    error_message = "env には "stg" または "prod" を指定してください。"
  }
}

variable "alert_threshold" {
  description = "直近5分間の確定エラー発報閾値（critical）"
  type        = number
  default     = 3
}

variable "warning_threshold" {
  description = "直近5分間の確定エラー警告閾値（warning）"
  type        = number
  default     = 1
}

variable "notify_handle" {
  description = "通知先のチャットハンドル（例: @ops-stg-placeholder@example.com）"
  type        = string
  default     = "@ops-notify-placeholder@example.com"
}
