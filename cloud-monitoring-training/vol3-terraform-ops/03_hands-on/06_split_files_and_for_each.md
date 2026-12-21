# 第6コマ：巨大 `.tf` からの卒業！サービス別ファイル分割と `for_each` 量産設計（約35分）

チームで数十個のモニターを管理するとき、1つの `monitors.tf` にすべてを詰め込むのはコンフリクトの温床です。
第6コマでは、Terraformの「同じフォルダ内の `.tf` は自動合体する」特性と **`moved` ブロック（またはステートを維持したままのファイル分割）**、さらに **`for_each` による共通モニターの一括量産** を使って、プロ仕様のディレクトリ構造へリファクタリングします！

---

## Step 1. 既存リソースのIDを変えずにファイルを分割する！

ここが一番面白いポイントです。Terraformにとってリソースの住所（アドレス）は **「ファイル名」ではなく `resource "種類" "リソース名"` のペア** だけで決まります！
つまり、`monitors.tf` の中に書いてあった `datadog_monitor.payment_latency_monitor` を、別ファイル `monitors_payment.tf` に切り取って貼り付けても、リソース名さえ変えなければ **Datadog上の既存モニターは削除も再作成もされず（`No changes.` のまま！）ファイルだけを綺麗に分割** できるのです。試してみましょう！

1. 作業ブランチを切ります。
   ```bash
   git checkout main
   git pull origin main
   git checkout -b feature/vol3-split-and-foreach
   ```
2. `terraform_ops/monitors.tf` のファイル名を **`terraform_ops/monitors_core.tf`** にリネームします。
   ```bash
   git mv terraform_ops/monitors.tf terraform_ops/monitors_core.tf
   ```
3. VS Codeで `terraform_ops/monitors_core.tf` を開き、後半にある `resource "datadog_monitor" "payment_latency_monitor" { ... }` のブロック丸ごとを切り取って、新規ファイル **`terraform_ops/monitors_payment.tf`** を作って貼り付け、両方とも保存します。

4. 本当に既存モニターが壊れないか `plan` で確かめてみましょう！
   ```bash
   python3 05_playground/scripts/inspect_hcl_and_security.py --dir terraform_ops

   # トライアル接続中の方（stg ステートで確認）
   source 05_playground/scripts/load_dd_env.sh
   cd terraform_ops
   terraform fmt
   terraform plan -state="states/stg.tfstate" -var-file="envs/stg.tfvars"
   cd ..
   ```
   ファイル名を変え、2ファイルに分割したにもかかわらず、なんと **`No changes. Your infrastructure matches the configuration.`**（差分ゼロ！）と表示されます！これで `monitors_core.tf` 担当者と `monitors_payment.tf` 担当者が同時にPRを出してもコンフリクトしなくなりました。

---

## Step 2. `for_each` で複数サービスの共通外形/ヘルスチェック監視を量産する

次に、「`order-api`・`payment-service`・`shipping-gateway` の3サービスすべてに、まったく同じ型で `5xxエラー急増監視` を入れたい」という場面を考えます。コピペで3ブロック書く代わりに、新規ファイル **`terraform_ops/monitors_5xx_matrix.tf`** を作って `for_each` で一気に定義しましょう！

```hcl
locals {
  api_5xx_targets = {
    "order-api" = {
      owner_team = "order-app-team"
      critical   = 5
      warning    = 2
    }
    "payment-service" = {
      owner_team = "payment-sre-team"
      critical   = 3
      warning    = 1
    }
    "shipping-gateway" = {
      owner_team = "logistics-ops-team"
      critical   = 4
      warning    = 2
    }
  }
}

resource "datadog_monitor" "service_5xx_monitor" {
  for_each = local.api_5xx_targets

  name = "[NovaMart][${var.env}] ${each.key} HTTP 5xx急増監視 [IaC]"
  type = "log alert"

  query = "logs(\"source:(novamart-app OR novamart-legacy) env:${var.env} service:${each.key} @http.status_code:>=500\").index(\"*\").rollup(\"count\").by(\"host\").last(\"5m\") >= ${each.value.critical}"

  message = <<-EOT
    {{#is_alert}}
    🚨【HTTP 5xx急増】[${var.env}] ${each.key} ({{host.name}}) で5xx応答が直近5分間に {{value}} 件発生しました。
    ・担当チーム: ${each.value.owner_team}
    1. アプリケーションの例外スタックトレースと直近デプロイを確認してください
    {{/is_alert}}
    通知先: ${var.notify_handle}
  EOT

  monitor_thresholds {
    critical = each.value.critical
    warning  = each.value.warning
  }

  tags = [
    "env:${var.env}",
    "service:${each.key}"
  ]
}
```

### 整形・検査・検証反映！
```bash
cd terraform_ops
terraform fmt
terraform validate
cd ..
python3 05_playground/scripts/inspect_hcl_and_security.py --dir terraform_ops
```
トライアル接続中の方は `cd terraform_ops && terraform plan -state="states/stg.tfstate" -var-file="envs/stg.tfvars"` を打ってみてください。1つの `resource` ブロックから **`Plan: 3 to add, 0 to change, 0 to destroy.`** と3サービス分のモニターが一気に生成されます！（確認後、`apply` まで流して `cd ..` で戻ってOKです。）

---

## Step 3. コミットして PR でマージする

```bash
git status
git add terraform_ops
git commit -m "Vol.3 第6コマ：モニター定義のサービス別ファイル分割とfor_each量産設計を導入"
git push -u origin feature/vol3-split-and-foreach
```
GitHubでPRを作成・マージし、`git checkout main && git pull origin main` で手元の `main` を最新化しておきましょう。

---

## 🌟 チャレンジ課題

もし将来リソース名自体（例：`novamart_error_monitor` ➔ `core_error_monitor`）をリネームしたくなった場合、そのまま名前を変えるとTerraformは「古い方を `destroy` して新しい方を `create`（モニターIDが変わってしまう！）」と判断します。Terraform 1.1以降で導入された、IDを壊さずにリネームするための **`moved { from = ... to = ... }`** ブロックの書き方を公式ドキュメントで調べてみましょう！

これで第6コマは完了です。次の第7コマでは「Providerアップデート時の廃止属性エラー対処」と「リリース異常時の切り戻し」を訓練します！
