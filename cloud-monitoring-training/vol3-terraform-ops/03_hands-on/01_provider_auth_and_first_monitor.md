# 第1コマ：Provider v4 認証と初めての `datadog_monitor` コード化デプロイ（約35分）

いよいよ実践ハンズオンのスタートです！
Vol.2の第8コマでは、Datadogの画面で作ったモニターをJSONとしてエクスポートしました。第1コマでは、そのモニターを **Terraform（`DataDog/datadog` Provider v4）のHCLコード** として立ち上げ、APIキーを1文字もコードに書かずにDatadog上へ自動作成します。

---

## Step 1. 作業ブランチを切り、スターターHCL一式をコピーする

ターミナルで `vol3-terraform-ops` 直下にいることを確認し、作業ブランチを作成して `terraform_starter` を `terraform_ops/` にコピーします。

```bash
cd vol3-terraform-ops

git checkout main
git pull origin main
git checkout -b feature/vol3-first-datadog-monitor

mkdir -p terraform_ops/states
cp -r 05_playground/terraform_starter/* terraform_ops/
```

VS Codeでコピーした以下の3ファイルを開いて見比べてみてください。

1. **`terraform_ops/providers.tf`**：`api_key` や `app_key` が一切書かれておらず、すべてのリソースに `project:novamart` と `managed_by:terraform` を自動付与する `default_tags` だけが定義されています。
2. **`terraform_ops/monitors.tf`**：Vol.2で作った本番確定エラー監視（Multi Alert `by {service,host}` ＋ `{{#is_alert}}` 条件分岐）が、`datadog_monitor` リソースとして変数（`${var.env}`、`${var.alert_threshold}`）付きで表現されています。
3. **`terraform_ops/envs/stg.tfvars`**：検証環境（`stg`）用の閾値（`alert_threshold = 5`）が入っています。

---

## Step 2. 静的セキュリティ＆HCL構文リンターを走らせる

Terraformを実行する前に、うっかりAPIキーの直書きやProvider v4の非推奨記法、クエリ末尾と `critical` 閾値の不一致がないかを同梱リンターで検査する習慣をつけましょう！

```bash
python3 05_playground/scripts/inspect_hcl_and_security.py --dir terraform_ops
```
`🎉 すべての静的チェックをパスしました！` と表示されればコード品質はバッチリです。

---

## Step 3. `terraform init / plan / apply` で Datadog 検証環境（`stg`）へデプロイする

### 🌐 Datadog 無料トライアル接続中の方
1. 環境変数をロードし、`terraform_ops` フォルダへ移動して初期化（Provider v4のダウンロード）を行います。
   ```bash
   source 05_playground/scripts/load_dd_env.sh
   cd terraform_ops
   terraform init
   terraform fmt
   terraform validate
   ```
2. 検証環境用のステート（`states/stg.tfstate`）と変数ファイル（`envs/stg.tfvars`）を指定して `plan` を確認します。
   ```bash
   terraform plan -state="states/stg.tfstate" -var-file="envs/stg.tfvars"
   ```
   **`Plan: 2 to add, 0 to change, 0 to destroy.`** と表示されることを確認します。
3. `apply` で実際にDatadog上へモニターを2つ誕生させましょう！
   ```bash
   terraform apply -state="states/stg.tfstate" -var-file="envs/stg.tfvars"
   ```
   `yes` を入力して数秒待つと、`Outputs:` に発行された `error_monitor_id` と `payment_latency_monitor_id` が表示されます！
4. ブラウザでDatadogの **`Monitors` ➔ `Manage Monitors`** を開いてみてください。末尾に `[IaC]` が付いた検証用モニター2件が一瞬で作成され、`managed_by:terraform` タグが付与されています！

### 💻 トライアル期限終了後・オフライン環境の方
外部通信なしで同じ `plan` と状態反映を確認できます（`vol3-terraform-ops` 直下で実行）。
```bash
python3 05_playground/scripts/simulate_drift_and_plan.py   --dir terraform_ops   --var-file terraform_ops/envs/stg.tfvars   --remote-state tmp_out/offline_stg_cloud.json   --apply
```

---

## Step 4. `.tfstate` と `.env` が除外されていることを確認して PR マージ！

`vol3-terraform-ops` 直下に戻り、`git status` を確認します。

```bash
# terraform_ops 内にいる場合は1つ上へ戻る
cd ..
git status
```
`.gitignore` によって `.env`、`.terraform/`、`states/*.tfstate` がすべて除外され、安全な `.tf` / `.tfvars` コードだけがコミット対象になっていることを確認してからPRを作成・マージしましょう！

```bash
git add terraform_ops
git commit -m "Vol.3 第1コマ：Datadog Provider v4構成と基本モニター2件をコード化"
git push -u origin feature/vol3-first-datadog-monitor
```
GitHubでPRを作成・セルフレビューしてマージし、`git checkout main && git pull origin main` で手元の `main` を最新化しておきます。

---

## 🌟 チャレンジ課題

Datadog画面で作られた `[IaC]` モニターを開き、タイトルの横にどんなタグが付いているか見てみましょう。`monitors.tf` の `tags = [...]` には書いていない `managed_by:terraform` と `project:novamart` が、`providers.tf` の `default_tags` のおかげで自動付与されていることが確認できます！

これで第1コマは完了です。次の第2コマでは「ログパイプラインのコード化」と「Grok `%` 記号の罠」を攻略します！
