# 第5コマ：1人2役で `.tf` コンフリクトを解消せよ！閉じカッコずれと `fmt / validate`（約35分）

Vol.1の第2コマでは小さなJSONファイルでコンフリクト解消を練習しましたが、実際のTerraform（`.tf`）ファイルで起きるコンフリクトは **「ヒアドキュメント（`<<-EOT`）やネストした波括弧 `{ }` が絡むため、記号を消すときに `}` を1個多く消してしまうミス」** が非常に起きやすいのが特徴です。
1人2役（AさんとBさん）で `.tf` のコンフリクトを引き起こし、リンターと `terraform fmt / validate` を武器に安全に解消しましょう！

---

## Step 1. 【Aさんの作業】決済遅延モニターの判定時間を `10m` に変えて先にマージする

1. 最新化した `main` からAさんのブランチ `feature/vol3-payment-window-a` を切ります。
   ```bash
   git checkout main
   git pull origin main
   git checkout -b feature/vol3-payment-window-a
   ```
2. VS Codeで `terraform_ops/monitors.tf` を開き、後半の `payment_latency_monitor` のクエリと通知文面を以下のように **`10m`（10分間）** に変更して保存します。
   - `query` 内の `.last("5m") >= 4` を **`.last("10m") >= 4`** に変更
   - `message` 内の `5分間に {{value}} 件` を **`10分間に {{value}} 件`** に変更
3. 静的リンターを通してからコミット＆プッシュし、GitHubでPRを作って **そのまま `main` へマージ** します！
   ```bash
   python3 05_playground/scripts/inspect_hcl_and_security.py --dir terraform_ops
   git add terraform_ops/monitors.tf
   git commit -m "Aさん：決済遅延監視の評価ウィンドウを10分間に拡大"
   git push -u origin feature/vol3-payment-window-a
   ```
   （※ブラウザでPR作成 ➔ `Merge pull request` まで完了させてください！）

---

## Step 2. 【Bさんの作業】古い `main` から同じモニターの閾値とタグを編集する

1. 手元で `main` に戻ります（**⚠️ ここでは絶対に `git pull` しません！** うっかりPullしてしまった場合は `git checkout -b feature/vol3-payment-tuning-b HEAD~1` で1つ前のコミットから切れます）。
   ```bash
   git checkout main
   git checkout -b feature/vol3-payment-tuning-b
   ```
2. `terraform_ops/monitors.tf` の同じ `payment_latency_monitor` において、以下のように閾値を **`5`** に変え、`tags` に `"tier:critical"` を1行足して保存します。
   - `query` 末尾の `.last("5m") >= 4` を **`.last("5m") >= 5`** に変更
   - `monitor_thresholds` の `critical = 4` を **`critical = 5`** に変更
   - `tags` を `["env:${var.env}", "service:payment-service", "tier:critical"]` に変更
3. コミット＆プッシュしてGitHubのPR作成画面を開くと、**`Can't automatically merge`（コンフリクト発生！）** になります。
   ```bash
   git add terraform_ops/monitors.tf
   git commit -m "Bさん：決済遅延監視の閾値を5件に変更しtierタグを追加"
   git push -u origin feature/vol3-payment-tuning-b
   ```

---

## Step 3. 手元で最新の `main` を取り込み、波括弧と閾値整合を守って解消する

1. 手元の `main` を最新化してから、Bさんのブランチにマージします。
   ```bash
   git checkout main
   git pull origin main
   git checkout feature/vol3-payment-tuning-b
   git merge main
   ```
2. VS Codeで `terraform_ops/monitors.tf` を開くと、`<<<<<<< HEAD` 〜 `>>>>>>> main` の衝突マーカーが出現しています。
   今回はAさんとBさんで相談し、**「Aさんの `10m`（10分間）と、Bさんの閾値 `5` 件・`tier:critical` タグの両方を合体して採用する」** ことになりました。
3. マーカー行をすべて消して、以下の正しいHCLブロックに整えて保存します。
   - `query` の末尾が **`.last("10m") >= 5`** になっていること
   - `message` の本文が **`10分間に {{value}} 件`** になっていること
   - `monitor_thresholds` の `critical` が **`5`** になっていること（クエリ末尾と一致！）
   - ブロック末尾の閉じ波括弧 `}` が過不足なく閉まっていること

4. **必ずコミット前に自動整形・バリデーション・静的リンターの3点セットを通します！**
   ```bash
   cd terraform_ops
   terraform fmt
   cd ..
   python3 05_playground/scripts/inspect_hcl_and_security.py --dir terraform_ops
   ```
   もし `<<<<<<<` の消し忘れや `}` の数ズレ、クエリ末尾と `critical` の数字ズレが1箇所でもあれば、このリンターが即座に教えてくれます！

5. `🎉 すべての静的チェックをパスしました！` が確認できたらコミット＆プッシュし、GitHubのPRをマージして手元の `main` もPullしておきましょう。
   ```bash
   git add terraform_ops/monitors.tf
   git commit -m "mainとのHCLコンフリクトを解消（10分間ウィンドウ＋閾値5件統合）"
   git push origin feature/vol3-payment-tuning-b
   ```
   （※ブラウザでPRマージ後、`git checkout main && git pull origin main` を実行！）

---

## 🌟 チャレンジ課題

なぜ今回はAさんとBさん、どちらも `payment-service` の箇所しか触っていないのに、ファイル全体のマージが止まって不安になったりしやすかったのでしょうか？もし明日さらにCさんが `order-api`、Dさんが `inventory-worker` のモニターを同じ `monitors.tf` に追加し始めたらどうなるか想像しながら、次の第6コマ（ファイル分割＆`for_each` 設計）へ進みましょう！
