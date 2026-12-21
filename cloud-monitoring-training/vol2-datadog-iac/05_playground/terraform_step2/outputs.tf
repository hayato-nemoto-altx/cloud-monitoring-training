output "generated_monitor_titles" {
  description = "生成された各サービスのモニタータイトル一覧"
  value = {
    for svc, reg in terraform_data.monitor_registry :
    svc => reg.output.monitor_title
  }
}

output "generated_files" {
  description = "出力されたJSONファイルのパス一覧"
  value       = [for f in local_file.monitor_json : f.filename]
}
