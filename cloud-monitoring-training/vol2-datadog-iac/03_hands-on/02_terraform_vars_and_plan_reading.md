# 第2コマ：変数（variable / tfvars）による環境分離と plan 差分の読み解き（約35分）

実務では「検証環境（`stg`）」と「本番環境（`prod`）」でほぼ同じ監視構成を作りつつ、**通知先チャンネルや発報閾値だけを環境ごとに切り替える** のが定石です。
また、`terraform plan` を読んだときに **「安全なその場更新（`~`）」** と **「一度消して作り直す再作成（`-/+`）」** を見分けられないと、本番のモニターIDが変わって履歴がリセットされる事故につながります。両方まとめて自分の手で体験しましょう！

---

## Step 1. 環境分離対応のTerraformコードを準備する

`vol2-datadog-iac` 直下にいることを確認し、新しいブランチを切って `terraform_step2` の一式をコピーします。

```bash
git checkout main
git pull origin main
git checkout -b feature/vol2-terraform-step2

mkdir -p terraform_work/step2
cp -r 05_playground/terraform_step2/* terraform_work/step2/
cd terraform_work/step2
```

VS Codeで以下の3ファイルを見比べてみてください。
- `variables.tf`：外から受け取る変数の型と入力バリデーション（`stg` か `prod` 以外はエラーにする安全装置）
- `main.tf`：`for_each = var.services` を使って、登録されたサービスの数だけループで一気にリソース定義を作る仕組み
- `envs/stg.tfvars` と `envs/prod.tfvars`：環境ごとの具体的な設定値リスト

---

## Step 2. `-var-file` で検証（`stg`）用設定を流し込んで `apply` する

まずは初期化と構文チェックを行い、`-var-file="envs/stg.tfvars"` を指定して検証環境用のリソースを作成します。

```bash
terraform init
terraform validate
terraform apply -var-file="envs/stg.tfvars"
```
`Plan: 4 to add`（`order-api` と `payment-service` の台帳2件＋JSONファイル2件）と出るので `yes` を入力します。
完了すると、一番下に `Outputs:` として `[TEST][stg] order-api エラー監視` などのタイトル一覧が表示されます！

---

## Step 3. 「その場更新（`~`）」と「破壊を伴う再作成（`-/+`）」の違いを体験する

ここがこのコマのハイライトです！

### 実験A：閾値だけを変えた場合 ➔ 安全な `~ update in-place`
VS Codeで `envs/stg.tfvars` を開き、3行目の `alert_threshold = 5` を **`alert_threshold = 4`** に書き換えて保存し、`plan` を実行してみてください。

```bash
terraform plan -var-file="envs/stg.tfvars"
```

`terraform_data.monitor_registry["order-api"]` の表示に注目してください！
```text
  # terraform_data.monitor_registry["order-api"] will be updated in-place
  ~ resource "terraform_data" "monitor_registry" {
        id     = "..."
      ~ input  = {
          ~ alert_threshold = 5 -> 4
```
左端の記号が黄色い **`~`（will be updated in-place）** になっています。これは既存リソースの `id` を壊さずに、設定値 `5 -> 4` だけを安全に書き換える更新です。`terraform apply -var-file="envs/stg.tfvars"`（`yes`）で反映してみましょう。

### 実験B：同じステートに対して別環境（`prod.tfvars`）を当ててしまった場合 ➔ 危険な `-/+` 再作成！
次に、同じ作業フォルダ（同じ `.tfstate`）のまま、うっかり本番用の `envs/prod.tfvars` を指定して `plan` だけ打ってみてください（※`apply` はしません！）。

```bash
terraform plan -var-file="envs/prod.tfvars"
```

出力が真っ赤と緑の **`-/+`** に変わりました！
```text
  # terraform_data.monitor_registry["order-api"] must be replaced
-/+ resource "terraform_data" "monitor_registry" {
      ~ id = "..." -> (known after apply)
```
`must be replaced`（削除してから作り直し）と出ています。もし実務で `stg` と `prod` のステート管理場所（Workspaceやディレクトリ）を分けずに上書き `apply` してしまうと、検証環境の監視が消えて本番設定に置き換わってしまいます。

> [!IMPORTANT]
> **現場で `terraform plan` を見るときの鉄則**
> 1. `apply` の前には必ず `Plan: X to add, Y to change, Z to destroy.` の **`Z to destroy` が意図通りの数字（通常は `0`）か** を指差し確認する。
> 2. `-/+`（must be replaced）が出たときは、「本当に作り直してIDが変わってもよい変更か？」を立ち止まって確認する。

---

## Step 4. 検証用リソースを片付けて PR でマージする

確認が終わったらローカル生成ファイルを `destroy` で綺麗に片付け、コードをコミット＆PRマージします。

```bash
terraform destroy -var-file="envs/stg.tfvars"
cd ../..

git status
git add terraform_work/step2
git commit -m "Vol.2 第2コマ：Terraform変数分離コードを追加（stg閾値4へ調整）"
git push -u origin feature/vol2-terraform-step2
```
GitHubでPRを作成・マージし、`git checkout main && git pull origin main` で手元の `main` を最新化しておきましょう。

---

## 🌟 チャレンジ課題

もし誰かが `variables.tf` のバリデーションを無視して `-var='env=development'` のように想定外の環境名を渡したらどうなるでしょうか？
`cd terraform_work/step2` で `terraform plan -var-file="envs/stg.tfvars" -var="env=development"` を打ってみて、`validation` ブロックが日本語エラーで優しくブロックしてくれる動きを確かめてみましょう！（その後は `cd ../..` で戻っておきます。）

これで無料トライアル開始前のTerraform基礎固めはバッチリ完了です！次の第3コマで、いよいよDatadogの扉を開きます。
