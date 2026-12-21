# 第8コマ：Vol.3 総仕上げミニ演習（監視コード拡張・ドリフト監査・静的検査・PR提出）（約40分）

ここまで7コマの完走、本当にお疲れ様でした！
最終コマでは、チーム開発のIaCリポジトリ運用を総仕上げする **3つの実践タスク（サービス別ファイル分割での新モニター実装・本番ドリフト監査・静的セキュリティ検査クリア）** に取り組み、Pull Request を提出します。

---

## 📂 ミッション要件の確認

VS Codeで以下の3ファイルを開いて要件を確認してください。
1. **要件定義書**：`05_playground/missions/vol3_capstone/mission_brief.md`
2. **本番ドリフト監査データ**：`05_playground/missions/vol3_capstone/prod_live_audit_snapshot.json`
3. **提出用レポート雛形**：`05_playground/missions/vol3_capstone/report_template.md`

---

## Step 1. 提出用ブランチを切り、まず「本番ドリフト監査」を実行する（タスク2）

```bash
git checkout main
git pull origin main
git checkout -b feature/vol3-capstone-submission
mkdir -p reports
cp 05_playground/missions/vol3_capstone/report_template.md reports/vol3_capstone_report.md
```

新しいモニターを追加する前に、今朝の本番監査スナップショット（`prod_live_audit_snapshot.json`）と現在のコードを `simulate_drift_and_plan.py` で突き合わせて、本番環境でどんなドリフトが起きているか調査しましょう！

```bash
python3 05_playground/scripts/simulate_drift_and_plan.py   --dir terraform_ops   --var-file terraform_ops/envs/prod.tfvars   --remote-state 05_playground/missions/vol3_capstone/prod_live_audit_snapshot.json
```

出力された `# ⚠️ Note:` と `~ critical = 99 -> 3` の差分をよく読み、**「なぜこんな危険なドリフトが起きていたのか」「処方箋A（コード正で上書き復旧）と処方箋Bのどちらを取るべきか」「一時的にアラートを止めたいときは本来Datadogの何機能を使うべきだったか（Vol.2 第7コマの復習！）」** を `reports/vol3_capstone_report.md` のセクション2に記入しましょう！
（※なお、第5コマであなたが `payment_latency_monitor` の閾値を `5` に変更しているため、そちらの差分もあわせて観察できます。）

---

## Step 2. `terraform_ops/monitors_inventory.tf` を新規実装する（タスク1）

`mission_brief.md` の **タスク1** の仕様に従い、既存ファイルとは独立した **`terraform_ops/monitors_inventory.tf`** を新規作成して `datadog_monitor "inventory_dlq_monitor"` を実装してください。

### 💡 実装時のチェックポイント
- `monitors_core.tf` や `monitors_order.tf` の書き方を参考にしてOKです。
- `query` 末尾の `>= ${var.alert_threshold}` と、`monitor_thresholds` 内の `critical = var.alert_threshold` を必ず一致させましょう。
- `tags` に `"env:${var.env}"` と `"service:inventory-worker"` を忘れずに入れましょう。

---

## Step 3. 自動整形・バリデーション・静的リンターをすべてクリアする（タスク3）

実装が終わったら、以下のチェックコマンドを順番に実行します。

```bash
# 1. Terraform 自動フォーマット（＋ validate / plan）
cd terraform_ops
terraform fmt -recursive
terraform validate
cd ..

# 2. 静的セキュリティ＆Provider v4 スキーマ検査（必須！）
python3 05_playground/scripts/inspect_hcl_and_security.py --dir terraform_ops
```
👉 **`🎉 すべての静的チェックをパスしました！`** と表示されるまでエラー・警告をゼロに仕上げてください。（Datadogトライアル接続中の方は、さらに `cd terraform_ops && terraform plan -state="states/stg.tfstate" -var-file="envs/stg.tfvars"` で `inventory_dlq_monitor` が `+ create` されることも確認してみましょう！）

---

## Step 4. レポートを仕上げ、機密ゼロを指差し確認して PR 提出！

1. `reports/vol3_capstone_report.md` の全項目を記入して保存します。
2. コミット前に **`git status` を実行し、`.env` や `*.tfstate`、`.terraform/` が一切含まれていないこと** を確認します！
   ```bash
   git status
   git add terraform_ops/monitors_inventory.tf reports/vol3_capstone_report.md
   git commit -m "Vol.3 総仕上げ：inventory監視のファイル分割実装と本番ドリフト監査レポートを追加"
   git push -u origin feature/vol3-capstone-submission
   ```
3. GitHub上で Pull Request を作成し、`Files changed` にAPIキー・Appキー・個人メールアドレスがないことをセルフレビューして提出完了です！

---

## 🎓 Vol.3 修了！最終巻（Vol.4）へ向けて

**Vol.3 全8コマの完走、本当にお疲れ様でした！！**
ここまでで、あなたはクラウド監視とIaC運用のコアスキルをすべて自分の手で動かして習得しました。

- API Key / App Key をコードから完全分離したセキュアな Terraform × Datadog Provider v4 運用ができる
- モニターだけでなく Grok ログパイプラインまでエスケープ罠を回避してクリーンにコード化できる
- `stg` 先行テスト ➔ PRレビュー ➔ `prod` 適用 ➔ 即 `main` マージの変更管理サイクルを回せる
- GUI手動変更（ドリフト）の検知・整合、`.tf` コンフリクト解消、サービス別ファイル分割、`for_each` 量産、Provider更新対応とロールバックができる

次はいよいよ最終巻 **`vol4-data-platform/`（Vol.4：データ基盤監視＆総合演習編）** です！ローカルDockerでのApache Airflow（DAGとTaskの監視設計）と **Snowflake 30日間無料トライアル** を使ったデータ鮮度・ロード監視を学び、実務入場前の総合卒業演習へと進みましょう！
