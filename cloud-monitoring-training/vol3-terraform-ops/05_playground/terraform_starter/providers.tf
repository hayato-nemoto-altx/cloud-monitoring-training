# 認証情報（DD_API_KEY / DD_APP_KEY / DD_HOST）はコードに書かず環境変数から自動取得します
provider "datadog" {
  default_tags {
    tags = {
      project    = "novamart"
      managed_by = "terraform"
    }
  }
}
