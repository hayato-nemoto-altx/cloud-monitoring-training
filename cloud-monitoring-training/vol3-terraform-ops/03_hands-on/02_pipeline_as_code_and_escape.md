# 第2コマ：`datadog_logs_custom_pipeline` のコード化と Grok `%` エスケープの罠（約35分）

モニターだけでなく、Vol.2の第4コマで手作りした **Log Pipeline（Grok Parser ＋ 標準属性リマッパー）** もTerraformでコード管理できます。
第2コマでは、実務でほぼ全員が一度は踏む **「Grokの `%{word:level}` を `.tf` に貼るとTerraformが構文エラーで止まる罠」** を体験し、最も美しい **`file()` 分離パターン** で解決します！

---

## Step 1. まずは「罠」を体験してみる（なぜ直書きすると壊れるのか？）

`vol3-terraform-ops` 直下で新しい作業ブランチを作ります。

```bash
git checkout main
git pull origin main
git checkout -b feature/vol3-pipeline-as-code
```

わざと失敗を体験するため、`terraform_ops/pipelines.tf` を新規作成し、Grokルールを文字列として直接書いた以下のコードを入れて保存してみてください。

```hcl
# ⚠️ わざとエラーを起こす実験用コード
resource "datadog_logs_custom_pipeline" "novamart_pipeline" {
  name       = "NovaMart Log Pipeline [IaC - ${var.env}]"
  is_enabled = true

  filter {
    query = "source:(novamart-app OR novamart-legacy) env:${var.env}"
  }

  processor {
    grok_parser {
      name       = "Parse shipping-gateway text logs"
      is_enabled = true
      source     = "message"
      samples = [
        "2026-11-15T05:10:12Z [ERROR] svc=shipping-gateway env=prod host=prod-ship-01 carrier=FASTEXPRESS code=SHP_503 latency=4520ms msg=\"Carrier API upstream timeout\""
      ]
      grok {
        support_rules = ""
        match_rules   = "shipping_text_rule %{word:level}"
      }
    }
  }
}
```

保存したら、静的リンター（または `cd terraform_ops && terraform validate`）を走らせてみましょう！

```bash
python3 05_playground/scripts/inspect_hcl_and_security.py --dir terraform_ops
```

即座に **`❌ [pipelines.tf:20行目] 未エスケープの Grok 記法 '%{word:level}' があります！`**（`terraform validate` では `Invalid template control keyword`）と怒られました！
Terraformにとって文字列中の `%{...}` はTerraform自身の制御構文（`%{if ...}` 等）を意味するため、DatadogのGrok記法と正面衝突してしまうのです。

---

## Step 2. `file()` 関数で外部ルールファイルを読み込むクリーン設計に直す

`%%{word:level}` とすべて `%` を2重に書き換える方法もありますが、それだと「Datadog画面のGrokテスト欄にコピペして試すときに毎回 `%` を1個消す手間」が発生してミスを誘発します。
代わりに `terraform_ops/rules/shipping_grok.txt`（すでに第1コマでコピー済み）を **`file()` 関数** で読み込めば、Grokルールそのままの形で安全に管理できます！

VS Codeで `terraform_ops/pipelines.tf` を以下の完成形に書き換えて保存しましょう（Status / Service / Message の3つの標準リマッパーも一緒にコード化します）。

```hcl
resource "datadog_logs_custom_pipeline" "novamart_pipeline" {
  name       = "NovaMart Log Pipeline [IaC - ${var.env}]"
  is_enabled = true

  filter {
    query = "source:(novamart-app OR novamart-legacy) env:${var.env}"
  }

  processor {
    grok_parser {
      name       = "Parse shipping-gateway text logs"
      is_enabled = true
      source     = "message"
      samples = [
        "2026-11-15T05:10:12Z [ERROR] svc=shipping-gateway env=prod host=prod-ship-01 carrier=FASTEXPRESS code=SHP_503 latency=4520ms msg=\"Carrier API upstream timeout\""
      ]
      grok {
        support_rules = ""
        match_rules   = trimspace(file("${path.module}/rules/shipping_grok.txt"))
      }
    }
  }

  processor {
    status_remapper {
      name       = "Map level to official status"
      is_enabled = true
      sources    = ["level"]
    }
  }

  processor {
    service_remapper {
      name       = "Map svc to official service"
      is_enabled = true
      sources    = ["svc"]
    }
  }

  processor {
    message_remapper {
      name       = "Map msg to official message"
      is_enabled = true
      sources    = ["msg"]
    }
  }
}
```

---

## Step 3. 検査を通して検証環境（`stg`）へ反映する

まず静的検査を再実行します。
```bash
python3 05_playground/scripts/inspect_hcl_and_security.py --dir terraform_ops
```
今度はエラー0件で `🎉 すべての静的チェックをパスしました！` になりました！

Datadogトライアル接続中の方は、`terraform_ops` で `validate` と `apply` を実行してDatadog上にパイプラインを作成しましょう。

```bash
source 05_playground/scripts/load_dd_env.sh
cd terraform_ops
terraform fmt
terraform validate
terraform apply -state="states/stg.tfstate" -var-file="envs/stg.tfvars"
cd ..
```
Datadogの `Logs ➔ Pipelines` 画面を開くと、`NovaMart Log Pipeline [IaC - stg]` が4つのプロセッサ入りで完璧に自動構築されています！

---

## Step 4. PRを作成してマージする

```bash
git status
git add terraform_ops/pipelines.tf
git commit -m "Vol.3 第2コマ：Log Pipelineをコード化しGrokルールを外部ファイル分離"
git push -u origin feature/vol3-pipeline-as-code
```
GitHubでPRを作成・マージし、`git checkout main && git pull origin main` で手元の `main` を最新にしておきましょう。

---

## 🌟 チャレンジ課題

`terraform_ops/rules/shipping_grok.txt` を開いて中身を見てみましょう。このファイルはTerraformの `.tf` ではないため、`%{word:level}` や `%{integer:latency_ms}` を1文字もエスケープせずにそのまま書けています。今後Grokルールを改良したいときは、Datadog画面でテストした1行をそのままこの `.txt` に貼り付けるだけで安全に更新できます！

これで第2コマは完了です。次の第3コマでは「検証（`stg`）先行テストから本番（`prod`）リリース・`main` マージ」までの実務フローを通します！
