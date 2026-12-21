# 第8コマ：Vol.3 総仕上げミニ演習（監視コード拡張・ドリフト監査・静的検査・PRセルフレビュー）（約40分）

ここまで7コマの完走、お疲れ様でした！
最終コマでは、チーム開発のIaCリポジトリ運用を総仕上げする **3つの実践タスク（サービス別ファイル分割での新モニター実装・本番ドリフト監査・静的セキュリティ検査クリア）** に取り組み、Pull Request のセルフレビュー＆セルフマージまで完遂します。

---

## 📂 ミッション要件の確認

VS Codeで以下の3ファイルを開いて要件を確認してください。
1. **要件定義書**：`05_playground/missions/vol3_capstone/mission_brief.md`
2. **本番ドリフト監査データ**：`05_playground/missions/vol3_capstone/prod_live_audit_snapshot.json`
3. **レポート雛形**：`05_playground/missions/vol3_capstone/report_template.md`

---

## Step 1. 作業用ブランチを切り、まず「本番ドリフト監査」を実行する（タスク2）

```bash
git checkout main
git pull origin main
git checkout -b feature/vol3-capstone-submission
mkdir -p reports
cp 05_playground/missions/vol3_capstone/report_template.md reports/vol3_capstone_report.md
```

新しいモニターを追加する前に、今朝の本番監査スナップショット（`prod_live_audit_snapshot.json`）と現在のコードを `simulate_drift_and_plan.py` で突き合わせて、本番環境でどんなドリフトが起きているか調査しましょう。

```bash
python3 05_playground/scripts/simulate_drift_and_plan.py \
  --dir terraform_ops \
  --var-file terraform_ops/envs/prod.tfvars \
  --remote-state 05_playground/missions/vol3_capstone/prod_live_audit_snapshot.json
```

出力された `# ⚠️ Note:` と `~ critical = 99 -> 3` の差分を読み、**「なぜこのドリフトが起きていたのか」「処方箋A（コード正で上書き復旧）と処方箋Bのどちらを取るべきか」「一時的にアラートを止めたいときは本来Datadogの何機能を使うべきだったか」** を `reports/vol3_capstone_report.md` のセクション2に記入しましょう。

---

## Step 2. `terraform_ops/monitors_inventory.tf` を新規実装する（タスク1）

`mission_brief.md` の **タスク1** の仕様に従い、既存ファイルとは独立した **`terraform_ops/monitors_inventory.tf`** を新規作成して `datadog_monitor "inventory_dlq_monitor"` を実装してください。

### 💡 実装時のポイント
- `monitors_core.tf` や `monitors_order.tf` の書き方を参考にしてOKです。
- `query` 末尾の `>= ${var.alert_threshold}` と、`monitor_thresholds` 内の `critical = var.alert_threshold` を一致させましょう。
- `tags` に `"env:${var.env}"` と `"service:inventory-worker"` を付与しましょう。

---

## Step 3. 自動整形・バリデーション・静的リンターをすべてクリアする（タスク3）

実装が終わったら、以下の検証コマンドを順番に実行します。

```bash
# 1. Terraform 自動フォーマット（＋ validate）
cd terraform_ops
terraform fmt -recursive
terraform validate
cd ..

# 2. 静的セキュリティ＆Provider v4 スキーマ検査（必須）
python3 05_playground/scripts/inspect_hcl_and_security.py --dir terraform_ops
```
👉 **`🎉 すべての静的チェックをパスしました！`** と表示されるまでエラー・警告をゼロに仕上げてください。

---

## Step 4. レポートを仕上げ、セルフレビュー＆セルフマージで完結させる

1. `reports/vol3_capstone_report.md` の全項目を記入して保存します。
2. コミット前に **`git status` を実行し、`.env` や `*.tfstate`、`.terraform/` が一切含まれていないこと** を確認します。
   ```bash
   git status
   git add terraform_ops/monitors_inventory.tf reports/vol3_capstone_report.md
   git commit -m "Vol.3 総仕上げ：inventory監視のファイル分割実装と本番ドリフト監査レポートを追加"
   git push -u origin feature/vol3-capstone-submission
   ```
3. GitHub上で Pull Request を作成し、**`Files changed`** タブにAPIキー・Appキー・個人メールアドレス・ステートファイルが含まれていないことをセルフレビューしたうえで、自分で **`Merge pull request`** を押して `main` へマージします。
4. マージ後、手元の `main` を最新化して完了です！
   ```bash
   git checkout main
   git pull origin main
   ```

---

## 🎓 Vol.3 修了！最終巻（Vol.4）へ向けて

**Vol.3 全8コマの完走、お疲れ様でした！**
次はいよいよ最終巻 **`vol4-data-platform/`（`cd ../vol4-data-platform`）** です。ローカルDockerでのApache Airflow（DAGとTaskの監視設計）、**Snowflake 30日間無料トライアル × SnowSQL** による監視クエリ開発、そして **Datadogカスタムクエリによるカスタムメトリクス取得とリリース手順書作成** へと進みましょう！
