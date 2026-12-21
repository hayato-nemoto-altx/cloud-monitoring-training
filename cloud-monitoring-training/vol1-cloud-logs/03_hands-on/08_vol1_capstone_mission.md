# 第8コマ：Vol.1 総仕上げミニ演習（新バッチ監視の設計・テスト・PRセルフレビュー）（約40分）

ここまで7コマの完走、お疲れ様でした！
最終コマでは、これまで学んだすべてのスキル（Gitブランチ運用、JSONログ調査、誤報の除外、検知漏れの防止、行動につながる通知テンプレート設計）を組み合わせて、**新規バッチサービスの監視ルールをゼロから設計・検証し、Pull Request のセルフレビュー＆マージまで完遂** します。

---

## 📂 ミッション要件と対象ファイルの確認

VS Codeで以下の3ファイルを開いて要件を確認してください。

1. **要件定義書**：`05_playground/missions/vol1_capstone/mission_brief.md`
   - NovaMartに新設される日次売上集計バッチ **`sales-report-batch`**（AWS Lambda）の監視要件5項目が書かれています。
2. **検証用稼働ログ**：`05_playground/missions/vol1_capstone/sales_batch_logs.jsonl`
   - 開発・検証環境のテストエラー、一時リトライ回復、計画メンテ時の注文0件スキップ（`NO_ORDERS_IN_WINDOW`）、別サービスのログ、および **本来検知すべき本番障害3件** が混在しています。
3. **レポート雛形**：`05_playground/missions/vol1_capstone/report_template.md`

---

## Step 1. 作業用ブランチを作成し、まずログの中身を調査する

```bash
git checkout main
git pull origin main
git checkout -b feature/vol1-capstone-sales-batch
mkdir -p monitors reports
cp 05_playground/missions/vol1_capstone/report_template.md reports/vol1_capstone_report.md
```

まずは `inspect_logs.py` を使って、`sales_batch_logs.jsonl` にどんなログが入っているか調査しましょう。

```bash
python3 05_playground/scripts/inspect_logs.py \
  05_playground/missions/vol1_capstone/sales_batch_logs.jsonl --show-records
```

明細を眺めながら、「どの行が誤報ノイズで、どの3行が本当に検知すべき本番障害か」を見極めてみてください。

---

## Step 2. 監視ルール `monitors/sales_report_batch_monitor.json` を作成する

`mission_brief.md` の5つの要件を満たすように、`monitors/sales_report_batch_monitor.json` を新規作成します（第4・5・7コマで作ったJSONを参考にしてOKです）。

### 🛠️ 作成後に必ず通す 3 つの自動検証

#### ① JSON構文チェック
```bash
python3 -m json.tool monitors/sales_report_batch_monitor.json
```

#### ② 誤報ゼロ・検知漏れゼロのシミュレーション検証
```bash
python3 05_playground/scripts/evaluate_log_monitor.py \
  --rule monitors/sales_report_batch_monitor.json \
  --logs 05_playground/missions/vol1_capstone/sales_batch_logs.jsonl
```
👉 **`✅ 正しく検知できた本番障害 : 3 / 3 件`、`⚠️ 不要な誤報 : 0 件`、`🚨 見逃した本番障害 : 0 件`** になり、`🎉 パーフェクト！` と表示されるまで条件を調整しましょう。

#### ③ Lambdaメモリ不足（`error_code: null`）時の通知プレビュー検証
```bash
python3 05_playground/scripts/generate_test_events.py \
  --scenario lambda_oom \
  --env prod \
  --output /tmp/test_sales_oom.json

python3 05_playground/scripts/render_alert_preview.py \
  --rule monitors/sales_report_batch_monitor.json \
  --event /tmp/test_sales_oom.json
```
👉 通知先が `#alert-novamart-batch` になっており、すべての品質チェックに `✅` が付いて `🎉 受け手が迷わず30秒で初動に入れる素晴らしい通知テンプレートです！` と出ることを確認しましょう（`error_code` が `null` でも `N/A` として安全に表示されるかも確認します）。

---

## Step 3. 検証レポートを記入し、セルフレビュー＆セルフマージで完結させる

1. `reports/vol1_capstone_report.md` を開き、工夫した点・検知された本番障害3件の内訳・通知プレビュー結果を記入して保存します。
2. 作成した2つのファイルをコミット＆プッシュします。
   ```bash
   git status
   git add monitors/sales_report_batch_monitor.json reports/vol1_capstone_report.md
   git commit -m "Vol.1 総仕上げ：sales-report-batch本番監視ルールと検証レポートを追加"
   git push -u origin feature/vol1-capstone-sales-batch
   ```
3. GitHub上で Pull Request を作成し、**`Files changed`** タブを開いて追加内容にタイポや余計なファイル混入がないことを自分の目でセルフレビューします。
4. 問題なければ自分で **`Merge pull request`** ➔ **`Confirm merge`** を実行し、手元のターミナルで `main` を最新化して完了です！
   ```bash
   git checkout main
   git pull origin main
   ```

---

## 🎓 Vol.1 修了！次巻（Vol.2）へ向けて

**全8コマの完走、お疲れ様でした！**
0からスタートして、クラウド監視とチーム開発の土台となる以下のスキルが身についています。

- Git / GitHub でブランチを切り、コンフリクトを解消しながら Pull Request のセルフレビューで安全に設定を管理できる
- AWS（CloudWatch / Lambda / EC2）やアプリのJSONログを構造的に読み解ける
- 環境分離・リトライ判定・除外設計を使い分け、「誤報ゼロ・検知漏れゼロ」の監視条件を組める
- メトリクスの評価ウィンドウとWarning / Critical閾値、そして初動を早める通知テンプレートを設計・テストできる

次の **『Vol.2：IaC基礎＆Datadog実践監視編』（`cd ../vol2-datadog-iac`）** では、Terraform の基本構文を学んだあと、**Datadog 14日間無料トライアル** を使って本物の監視SaaS上にログパイプライン・モニター・静観設定（Downtime）を構築していきます！
