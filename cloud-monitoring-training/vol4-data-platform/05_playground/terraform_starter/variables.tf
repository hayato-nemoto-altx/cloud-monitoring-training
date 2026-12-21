variable "env" {
  description = "対象環境名（stg または prod）"
  type        = string
  default     = "prod"

  validation {
    condition     = contains(["stg", "prod"], var.env)
    error_message = "env には "stg" または "prod" を指定してください。"
  }
}

variable "freshness_critical_min" {
  description = "マートテーブルの許容最大更新遅延（分）"
  type        = number
  default     = 120
}

variable "freshness_warning_min" {
  description = "マートテーブルの更新遅延予兆警告（分）"
  type        = number
  default     = 60
}

variable "error_backlog_critical" {
  description = "注文取り込みキューのERROR滞留アラート閾値（件数）"
  type        = number
  default     = 10
}

variable "error_backlog_warning" {
  description = "注文取り込みキューのERROR滞留警告閾値（件数）"
  type        = number
  default     = 3
}

variable "notify_handle" {
  description = "通知先のチャットハンドル"
  type        = string
  default     = "@ops-data-placeholder@example.com"
}
