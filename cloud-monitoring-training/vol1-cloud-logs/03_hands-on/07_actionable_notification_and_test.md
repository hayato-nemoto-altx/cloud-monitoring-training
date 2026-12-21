# 第7コマ：受け手が即動ける通知テンプレート設計とテストデータ検証（約35分）

どんなに完璧な条件でアラートを鳴らしても、チャットに届いたメッセージが **`[Alert] Error occurred! 確認してください。`** の1行だけだったらどうなるでしょうか？
受け取ったメンバーは「えっ、本番？検証？」「どのサービスのどのサーバー？」「何から見ればいいの？」とゼロから探し回ることになり、復旧（MTTR）が大幅に遅れてしまいます。

第7コマでは、ログの中身を動的に差し込む **テンプレート変数（`{{変数名}}`）** を使って即座に初動に入れる通知文面を設計し、テストデータを生成してプレビュー検証する手順を体験します！

---

## Step 1. 「不親切な通知テンプレート」をプレビューしてみる

まず作業ブランチを切り、改善前のテンプレート設定を `monitors/order_notification.json` にコピーします。

```bash
git checkout main
git pull origin main
git checkout -b feature/improve-alert-template
mkdir -p monitors
cp 05_playground/sample_configs/notification_bad_template.json monitors/order_notification.json
```

同梱の `render_alert_preview.py` で、実際に障害イベントが起きたときにチャットへどう表示されるかテストしてみましょう。

```bash
python3 05_playground/scripts/render_alert_preview.py   --rule monitors/order_notification.json   --event 05_playground/sample_logs/lambda_timeout_sample.json
```

### 実行結果の確認
```text
==========================================
📢 送信先チャンネル: #alert-novamart-order
📌 件名: [Alert] Error occurred!
------------------------------------------
何かエラーが起きました。確認してください。
==========================================

=== 通知テンプレート品質チェック ===
  ✅ 変数展開チェック: すべての {{変数}} が正常に展開されました
  ⚠️ 環境名 ({{env}}) の明記
  ⚠️ サービス名 ({{service}}) の明記
  ⚠️ 対象ホスト/関数 ({{host}}) の明記
  ⚠️ エラー詳細 ({{message}}) の明記
  ⚠️ 初動対応・確認ポイントの案内
```

これでは深夜や休日に対応にあたるメンバーが途方に暮れてしまいますね。

---

## Step 2. テストイベント生成ツールで検証用データを作る

監視設定を作ったあとは、必ず **「想定している障害パターンのテストイベント」** を流して文面が崩れないか確認します。
同梱の `generate_test_events.py` を使って、`order-api` のDB接続タイムアウトイベントを `/tmp/test_order_timeout.json` に生成してみましょう！

```bash
python3 05_playground/scripts/generate_test_events.py   --scenario db_timeout   --env prod   --output /tmp/test_order_timeout.json

cat /tmp/test_order_timeout.json
```

出力されたJSONに `timestamp`, `env`, `service`, `host`, `error_code`, `message` といったキーが含まれていることを確認してください。

---

## Step 3. 30秒で初動に入れる通知テンプレートへ書き換える

VS Codeで `monitors/order_notification.json` を開き、`title_template` と `body_template` を以下のように改善して保存します（JSON内の改行は `
` で表現します）。

```json
{
  "monitor_name": "注文API 本番障害監視",
  "service": "order-api",
  "env": "prod",
  "levels": ["error"],
  "only_final_failure": true,
  "include_error_codes": [],
  "exclude_error_codes": ["VALIDATION_ERROR", "COUPON_EXPIRED"],
  "notify_channel": "#alert-novamart-order",
  "title_template": "[CRITICAL][{{env}}] {{service}} 障害検知 (code: {{error_code}})",
  "body_template": "発生時刻: {{timestamp}}
対象ホスト: {{host}}
エラー詳細: {{message}}

【初動対応ステップ】
1. 直近1時間以内のデプロイ有無を確認
2. RDSおよび連携先サービスの稼働状態を確認"
}
```

### テストイベントを流し込んでプレビュー確認！
```bash
python3 05_playground/scripts/render_alert_preview.py   --rule monitors/order_notification.json   --event /tmp/test_order_timeout.json
```

```text
==========================================
📢 送信先チャンネル: #alert-novamart-order
📌 件名: [CRITICAL][prod] order-api 障害検知 (code: DB_CONNECTION_TIMEOUT)
------------------------------------------
発生時刻: 2026-12-21T03:50:52Z
対象ホスト: prod-order-02
エラー詳細: Could not connect to primary RDS instance within 5,000ms

【初動対応ステップ】
1. 直近1時間以内のデプロイ有無を確認
2. RDSおよび連携先サービスの稼働状態を確認
==========================================

=== 通知テンプレート品質チェック ===
  ✅ 変数展開チェック: すべての {{変数}} が正常に展開されました
  ✅ 環境名 ({{env}}) の明記
  ✅ サービス名 ({{service}}) の明記
  ✅ 対象ホスト/関数 ({{host}}) の明記
  ✅ エラー詳細 ({{message}}) の明記
  ✅ 初動対応・確認ポイントの案内

🎉 受け手が迷わず30秒で初動に入れる素晴らしい通知テンプレートです！
```

スマホの通知バナー（件名）を見た瞬間に「本番の `order-api` でDB接続タイムアウトが起きた！」と分かり、本文を開けば対象ホストと最初にやるべき確認手順がすぐ目に入るようになりました！

---

## Step 4. コミットして Pull Request でマージする

```bash
python3 -m json.tool monitors/order_notification.json
git add monitors/order_notification.json
git commit -m "order-api監視に変数埋め込みと初動手順付きの通知テンプレートを設定"
git push -u origin feature/improve-alert-template
```
GitHubでPRを作成・マージし、手元の `main` も `git checkout main && git pull origin main` で最新にしておきましょう。

---

## 🌟 チャレンジ課題

テンプレート変数を書くときに一番多いミスは **`{{servce}}` のようなスペルミス（タイポ）** です。
手元でわざと `{{service}}` を `{{service_name}}` に書き換えて `render_alert_preview.py` を実行し、`❌ 未展開の変数があります` と検出される動きを確かめてから、`git checkout -- monitors/order_notification.json` で元に戻してみましょう！

さあ、次はいよいよVol.1の最終回、第8コマ（総仕上げミニ演習）です！
