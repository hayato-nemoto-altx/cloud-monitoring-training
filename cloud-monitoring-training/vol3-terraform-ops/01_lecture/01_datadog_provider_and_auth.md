# 座学①：Datadog Terraform Provider v4 の仕組みと認証・エスケープの罠

TerraformでDatadogを操作するときは、Datadog公式が公開している **`DataDog/datadog` プロバイダー（v4系）** を使用します。最初にここだけ押さえておけば、初心者がハマる認証エラーと構文エラーの9割を回避できます！

---

## 1. なぜキーが「2種類」必要なのか？（API Key と Application Key）

Vol.2でログを送信したときは **API Key** の1本だけで動きました。しかし、Terraformでモニターやパイプラインを作成・変更・削除するときは **2本のキー** が必要になります。

| キーの種類 | 環境変数名 | 役割のイメージ |
| :--- | :--- | :--- |
| **① API Key** | `DD_API_KEY` | **「どの組織（Organization）宛ての通信か」** を証明する受付通行証（ログやメトリクスの送信に使用） |
| **② Application Key** | `DD_APP_KEY` | **「誰の権限で設定を読み書きするか」** を証明する操作鍵（モニター作成、パイプライン編集、設定取得などの管理API操作に必須） |

### 🔒 認証情報をコードに書かない「環境変数渡し」がプロの鉄則
プロバイダー設定（`providers.tf`）には、`api_key` や `app_key` を1行も書かず共通タグ設定のみにしておきます。

```hcl
provider "datadog" {
  default_tags {
    tags = {
      managed_by = "terraform"
      project    = "novamart"
    }
  }
}
```
こうしておけば、ターミナルの環境変数 **`DD_API_KEY`**、**`DD_APP_KEY`**、**`DD_HOST`** をTerraformが自動で読み取ってくれます。うっかり `.tfvars` ごとAPIキーをGitHubへPushしてしまう情報漏洩リスクを仕組みからゼロにできます！

---

## 2. リージョン指定（`DD_HOST` / `api_url`）の落とし穴

Datadogプロバイダーのデフォルト接続先は米国（US1：`https://api.datadoghq.com`）です。東京（AP1）やUS5などで作ったトライアル環境に繋ぐときは、必ずリージョンに合ったAPIエンドポイントを指定します。

| ブラウザのURL | Terraformに渡す `DD_HOST`（または `api_url`） |
| :--- | :--- |
| `https://ap1.datadoghq.com/...`（東京 AP1） | **`https://api.ap1.datadoghq.com`** |
| `https://app.datadoghq.com/...`（米国 US1） | **`https://api.datadoghq.com`** |
| `https://us3.datadoghq.com/...`（米国 US3） | **`https://api.us3.datadoghq.com`** |
| `https://us5.datadoghq.com/...`（米国 US5） | **`https://api.us5.datadoghq.com`** |
| `https://app.datadoghq.eu/...`（欧州 EU1） | **`https://api.datadoghq.eu`** |

> [!WARNING]
> **末尾に `/api/` を付けてはいけません！**
> `https://api.ap1.datadoghq.com/api/` のように書いてしまうとURLが二重になり `404 / 403` エラーになります。本巻に同梱の環境変数ローダー（`source 05_playground/scripts/load_dd_env.sh`）を使えば、`DD_SITE=ap1.datadoghq.com` から正しい `DD_HOST` を自動組み立てしてくれるので安心です。

---

## 3. 現場で頻出する「2つのHCL構文トラップ」

### トラップ①：モニタークエリ末尾の数値と `monitor_thresholds.critical` は必ず一致させる！
`datadog_monitor` では、クエリ文字列の末尾にある数値と、`monitor_thresholds` ブロックの `critical` の値が食い違っていると、`terraform plan` 実行時にDatadog APIのバリデーションで弾かれます。
- ❌ **ダメな例**：クエリ末尾が `>= 3` なのに、`critical = 5` になっている
- ✅ **正しい書き方**：両方とも同じ変数 **`${var.alert_threshold}`** を参照させて絶対にズレないようにする！

### トラップ②：Grok Parser の `%{word:level}` をそのまま `.tf` に書くとエラーになる！
実はTerraform（HCL）の文字列の中では、`${...}` と同じように **`%{...}`（パーセント＋波括弧）もTerraform自身の予約構文（if文やループ用のテンプレート制御記号）** として解釈されます。
そのため、DatadogのGrokルール `%{word:level}` をそのまま `.tf` ファイルの中に貼ると、Terraformが `Invalid template control keyword` と怒って止まります！

回避する方法は2つあります。
1. **別ファイル（`rules/shipping_grok.txt`）に切り出して `file("${path.module}/rules/shipping_grok.txt")` で読み込む（一番おすすめ！）**：`file()` 関数は中身をただの文字列として読むため、Datadog画面でテストしたGrokルールを1文字も変えずにそのままコピペできます。
2. `.tf` 内に直接書く場合は **`%%{word:level}`** のように `%` を2つ重ねてエスケープする。

第2コマでこの安全な `file()` 分離パターンを実際に動かして体験します！
