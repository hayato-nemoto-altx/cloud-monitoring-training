# 認証情報（DD_API_KEY / DD_APP_KEY / DD_HOST）は環境変数から自動取得します
provider "datadog" {
  default_tags {
    tags = {
      project    = "novamart"
      domain     = "data-platform"
      managed_by = "terraform"
    }
  }
}
