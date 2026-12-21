# 第1コマ：初めてのTerraform（ローカルファイル生成で学ぶ init / plan / apply / destroy）（約30分）

お疲れ様です！Vol.2の実践ハンズオン第1コマでは、まだクラウドアカウントや無料トライアルを一切使わず、自分のパソコンの中だけで **Terraform（IaC）の基本4コマンド** と **ステートファイル（`.tfstate`）の動き** を体で覚えます。

---

## Step 1. 作業用ブランチを切り、スターターコードを準備する

まずはターミナルでリポジトリを最新化し、`vol2-datadog-iac` フォルダへ移動してから作業ブランチを作ります。

```bash
# 親フォルダにいる場合は vol2-datadog-iac へ移動
cd vol2-datadog-iac

git checkout main
git pull origin main
git checkout -b feature/vol2-terraform-step1

mkdir -p terraform_work/step1
cp 05_playground/terraform_step1/*.tf terraform_work/step1/
cd terraform_work/step1
```

VS Codeで `vol2-datadog-iac/terraform_work/step1/main.tf` を開いて中身を見てみましょう。

```hcl
resource "local_file" "order_monitor_spec" {
  filename = "${path.module}/generated/order_api_monitor.json"

  content = jsonencode({
    monitor_name   = "[CRITICAL][prod] order-api 本番確定エラー監視"
    service        = "order-api"
    env            = "prod"
    alert_count    = 3
    window_minutes = 5
    notify_channel = "#alert-novamart-order"
  })
}
```
これは「`generated/order_api_monitor.json` というファイルをこの中身で作っておいてね」という **完成図（宣言）** です。

---

## Step 2. Terraform の基本4ステップを順番に動かす

### ① `terraform init`（初期化・プラグインの取得）
最初に1回だけ、指定されたプロバイダー（今回は `hashicorp/local`）をダウンロードして作業フォルダを初期化します。

```bash
terraform init
```
緑色の文字で **`Terraform has been successfully initialized!`** と出れば成功です。フォルダ内に `.terraform/`（プラグイン置き場）と `.terraform.lock.hcl`（バージョン固定ファイル）が作られます。

### ② `terraform fmt` ＆ `terraform validate`（自動整形と構文検査）
コードにタイポや文法ミスがないか検査します。
```bash
terraform fmt
terraform validate
```
`Success! The configuration is valid.` と表示されれば文法OKです！

### ③ `terraform plan`（実行前の差分シミュレーション）
いきなり環境を変更せず、「何が新しく作られ、何が消えるか」の設計図を表示させます。
```bash
terraform plan
```
出力の中に緑色の **`+`** マークで **`# local_file.order_monitor_spec will be created`** と **`Plan: 1 to add, 0 to change, 0 to destroy.`** が表示されていることを確認してください。

### ④ `terraform apply`（実環境への反映）
計画に問題がないことを確認したら、実際に反映します。
```bash
terraform apply
```
途中で `Do you want to perform these actions?` と最終確認を聞かれるので、**`yes`** と入力して Enter を押します。
`Apply complete! Resources: 1 added, 0 changed, 0 destroyed.` と出たら、生成されたファイルの中身を見てみましょう！

```bash
python3 -m json.tool generated/order_api_monitor.json
```

---

## Step 3. 「冪等性（べきとうせい）」と「ステート台帳」を体験する

### ① 何も変えずに2回目の `terraform plan` を打ってみる
```bash
terraform plan
```
**`No changes. Your infrastructure matches the configuration.`** と出ます！同じコードを何回流しても二重作成されないこの性質を「冪等性」と呼びます。

### ② 作られたファイルをわざと手で消してから `terraform plan` を打ってみる
もし誰かが誤って本番の設定を手動で消してしまったらどうなるでしょうか？試してみましょう！

```bash
rm generated/order_api_monitor.json
terraform plan
```
なんと、Terraformはフォルダ内の台帳ファイル **`terraform.tfstate`** と現実のディスクを見比べて「あれっ、あるはずのファイルが消えているぞ！」と即座に気づき、再び **`Plan: 1 to add`**（再作成）を提案してくれます。`terraform apply`（`yes`）を実行すると元通りに自動復旧します！

### ③ `terraform destroy` で綺麗に片付ける
不要になったリソースをコード管理下から安全に撤去するときは `destroy` を使います。
```bash
terraform destroy
```
赤色の `-` マーク（`1 to destroy`）を確認して `yes` を入力すると、`generated/order_api_monitor.json` が綺麗に削除されます。

---

## Step 4. `.tfstate` がGitに含まれないことを確認してPRマージする

`vol2-datadog-iac` 直下に戻り、`git status` で何がコミット対象になっているか確認しましょう。

```bash
cd ../..
git status
```

`.gitignore` の働きにより、巨大な `.terraform/` や機密を含みうる `terraform.tfstate` は除外され、**あなたが用意した `.tf` コードと `.terraform.lock.hcl` だけ** が追跡対象になっています。安心してコミット＆PRマージしましょう！

```bash
git add terraform_work/step1
git commit -m "Vol.2 第1コマ：Terraform基本ワークフローの確認コードを追加"
git push -u origin feature/vol2-terraform-step1
```
GitHubでPRを作成・マージし、手元の `main` を `git checkout main && git pull origin main` で最新化しておきます。

---

## 🌟 チャレンジ課題

`terraform_work/step1/main.tf` の下に2つ目の `resource "local_file" "payment_monitor_spec"` ブロックを追加し、`generated/payment_service_monitor.json` も同時に生成されるようにして `terraform plan`（`2 to add` になること）を試してみましょう！（試したあとは `terraform destroy` で片付けておきましょう。）

これで第1コマは完了です！次は実務で必須の「変数による環境分離」と「危険な `plan` 差分の見抜き方」を学びます。
