# 第3コマ：検証（`stg`）先行反映から本番（`prod`）適用・`main` マージまでのPR運用（約35分）

ここまで検証環境（`stg`）だけを触ってきましたが、いよいよ **本番環境（`prod`）の監視** をTerraform管理下に置きます。
第3コマでは、現場で最も大切な変更管理リズムである **「①ブランチ作成 ➔ ②検証（`stg`）へ先行デプロイして動作確認 ➔ ③PR作成・セルフレビュー ➔ ④本番（`prod`）デプロイ ➔ ⑤忘れず即 `main` マージ」** を一気通貫で体験します！

---

## Step 1. まず現在の `main` コードで本番（`prod`）初期環境を構築する

その前に、現在の最新 `main` ブランチを使って本番用ステート（`states/prod.tfstate`）に初回デプロイしておきましょう。
**ステートファイルを `stg.tfstate` と `prod.tfstate` に明確に分ける** のが上書き事故を防ぐポイントです！

```bash
git checkout main
git pull origin main

# --- トライアル接続中の方 ---
source 05_playground/scripts/load_dd_env.sh
cd terraform_ops
terraform plan -state="states/prod.tfstate" -var-file="envs/prod.tfvars"
terraform apply -state="states/prod.tfstate" -var-file="envs/prod.tfvars"
cd ..

# --- オフライン環境の方 ---
python3 05_playground/scripts/simulate_drift_and_plan.py   --dir terraform_ops   --var-file terraform_ops/envs/prod.tfvars   --remote-state tmp_out/offline_prod_cloud.json   --apply
```
これでDatadog上に `[NovaMart][stg] ...` と `[NovaMart][prod] ...` の両環境が綺麗に並んで稼働する状態になりました！

---

## Step 2. 監視改修タスク発生！ブランチを切って `stg` で先行検証する

> 💬 **改修依頼**：「確定エラー監視の通知文面に、障害対応用のダッシュボード案内（`3. サービス別メトリクスダッシュボードでリソースひっ迫有無を確認してください`）を1行追記してほしいです！」

1. 作業ブランチを切ります。
   ```bash
   git checkout -b feature/vol3-add-dashboard-step
   ```
2. VS Codeで `terraform_ops/monitors.tf` を開き、`novamart_error_monitor` の `message` 内にある手順 `2. Log Explorer で...` のすぐ下の行に以下を1行追記して保存します。
   ```text
       3. サービス別メトリクスダッシュボードでリソースひっ迫有無を確認してください
   ```
3. 静的チェックを通したあと、**いきなり本番（`prod`）には当てず、まず検証（`stg`）だけに `plan / apply`** します！
   ```bash
   python3 05_playground/scripts/inspect_hcl_and_security.py --dir terraform_ops

   # トライアル接続中の方：まず stg だけに反映！
   cd terraform_ops
   terraform fmt
   terraform plan -state="states/stg.tfstate" -var-file="envs/stg.tfvars"
   ```
   出力が **`Plan: 0 to add, 1 to change, 0 to destroy.`**（`~ update in-place` で `message` だけが変更され、モニターIDが変わらないこと！）を確認してから `stg` に `apply` します。
   ```bash
   terraform apply -state="states/stg.tfstate" -var-file="envs/stg.tfvars"
   cd ..
   ```
   *(※オフライン環境の方は `simulate_drift_and_plan.py` を `stg.tfvars` / `offline_stg_cloud.json` で実行してください。)*

---

## Step 3. GitHub で Pull Request を作成し、`plan` 結果を添える

`stg` での表示崩れがないことを確認したら、本番適用の前にコミット＆プッシュしてGitHub上でPRを作成します。

```bash
git add terraform_ops/monitors.tf
git commit -m "確定エラー監視の初動手順にダッシュボード確認ステップを追記"
git push -u origin feature/vol3-add-dashboard-step
```

ブラウザでGitHubのPR作成画面を開きます。このときPRの説明欄（Description）に以下の2行を添えるのが実務のベストプラクティスです！（**※まだマージボタンは押しません**）
- `stg` 環境にて `apply` および通知文面の表示確認済み
- `prod` 向け `terraform plan` 結果：`0 to add, 1 to change, 0 to destroy`（既存モニターの `destroy` なし）

---

## Step 4. 本番（`prod`）へ適用し、直後に PR を `main` マージする！

レビュー承認が下りて本番リリース時刻になった想定で、以下の3つをセットで実行します。

1. **本番適用直前のコンフリクト確認**：他のメンバーが先に `main` を更新していないか `git fetch origin main` で確認します。
2. **本番（`prod`）への `plan` ＆ `apply`**：
   ```bash
   # トライアル接続中の方
   cd terraform_ops
   terraform plan -state="states/prod.tfstate" -var-file="envs/prod.tfvars"
   # ↑ 必ず "0 to add, 1 to change, 0 to destroy" を指差し確認してから apply！
   terraform apply -state="states/prod.tfstate" -var-file="envs/prod.tfvars"
   cd ..
   ```
   *(※オフライン環境の方は `simulate_drift_and_plan.py --apply` を `prod.tfvars` / `offline_prod_cloud.json` に対して実行します。)*
3. **直ちに GitHub の PR を `Merge pull request` して手元の `main` を Pull する！**
   ```bash
   git checkout main
   git pull origin main
   ```

> [!WARNING]
> もし Step 4 の「本番 `apply`」だけやって「PRの `main` マージ」を忘れたまま退勤すると、翌日別の人が `main` から本番 `apply` した瞬間にあなたの追記が消えてしまいます。**「本番 `apply` と `main` マージは必ずその日のうちにセットで完結させる」** を合言葉にしましょう！

---

## 🌟 チャレンジ課題

なぜ実務のチーム開発では、今回手元で使った `states/prod.tfstate` を個人のノートPCに置くのではなく、**AWS S3バケット（リモートバックエンド）＋ State Lock** に置くのでしょうか？「もし2人のエンジニアが各自のPCに別々の `.tfstate` を持って同じDatadog環境に `apply` したら何が起きるか」を想像してみましょう！

これで第3コマは完了です。次の第4コマでは、現場あるある第1位の「誰かがWeb画面から勝手にモニターを書き換えていた（ドリフト）事件」を解決します！
