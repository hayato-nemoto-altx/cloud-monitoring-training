# 第5コマ：検知漏れ（サイレント障害）を防げ！クエリ条件の落とし穴（約35分）

第4コマでは「鳴りすぎる誤報」を止めました。しかし、誤報を恐れて条件を狭く絞りすぎると、今度は監視で最も危険な **「本番でシステムが落ちているのにアラートが1通も鳴らない（サイレント障害・検知漏れ）」** という失敗が起きます。

第5コマでは、注文API `order-api` の監視ルールに潜む「ピンポイント指定の罠」を見つけ出し、**未知のエラーやAWS基盤エラーも取りこぼさない堅牢な監視条件** へと改善します！

---

## 📋 今回のシナリオ

`order-api` の開発チームから、ヒヤリとする報告が入りました。

> 💬 **相談内容**：「先月DBデッドロックの障害があったあと、`DB_DEADLOCK` を監視するルールを入れてもらいましたよね。ところが昨日、DB接続タイムアウトやコンテナのメモリ不足（OOM）で注文エラーが多発していたのに、アラートが **1件しか** 鳴りませんでした。取りこぼしがないように直してほしいです！」

---

## Step 1. 現状の「絞りすぎた監視ルール」で何が漏れたか診断する

作業ブランチを切り、現状のルールファイルを `monitors/order_monitor.json` にコピーします。

```bash
git checkout main
git pull origin main
git checkout -b feature/fix-order-missed-alerts
mkdir -p monitors
cp 05_playground/sample_configs/order_monitor_narrow.json monitors/order_monitor.json
```

昨日のログ（`order_events_day2.jsonl`）に対してシミュレータを実行してみましょう！

```bash
python3 05_playground/scripts/evaluate_log_monitor.py   --rule monitors/order_monitor.json   --logs 05_playground/sample_logs/order_events_day2.jsonl
```

### 実行結果の確認
```text
=== 監視ルール評価結果: 注文API 本番障害監視（ピンポイント指定版） ===
評価ログ総数 : 10 件（うち本来検知すべき本番障害: 5 件）
アラート発報 : 1 件
  ✅ 正しく検知できた本番障害 : 1 / 5 件
  ⚠️ 不要な誤報（ノイズ）     : 0 件
  🚨 見逃した本番障害（漏れ） : 4 件

--- 🚨 見逃した本番障害（検知漏れ）の内訳 ---
  ・2026-11-02T03:12:05Z | source=app.log | code=DB_CONNECTION_TIMEOUT | 内容: 本番障害：DB接続タイムアウト (Could not connect to primary RDS instance within 5,000ms)
  ・2026-11-02T04:15:48Z | source=app.log | code=INVENTORY_API_502 | 内容: 本番障害：在庫サービス連携502エラー (Upstream inventory-worker returned HTTP 502 Bad Gateway)
  ・2026-11-02T04:55:02Z | source=app.log | code=REDIS_CLUSTER_DOWN | 内容: 本番障害：セッション用Redis接続失敗 (Connection refused by Redis cluster node)
  ・2026-11-02T06:05:33Z | source=aws.ecs | code=None | 内容: 本番障害：コンテナメモリ不足(OOM)強制終了(error_codeなし) (Container killed due to OutOfMemoryError (exit code 137))
```

### 🔍 なぜ4件も見逃してしまったのか？
`monitors/order_monitor.json` を見ると、`"include_error_codes": ["DB_DEADLOCK"]` と **特定のエラーコード1つだけを決め打ち** していました。その結果：
1. 同じDB系でも別コードの `DB_CONNECTION_TIMEOUT` や、外部連携エラー `INVENTORY_API_502`、`REDIS_CLUSTER_DOWN` がすべて素通りしてしまった。
2. さらに一番下の `06:05:33Z`（コンテナメモリ不足による強制終了）は、第3コマで見たLambdaタイムアウトと同じく **AWS基盤側（`aws.ecs`）が出したログなので `error_code` 自体が `null`（なし）** です。エラーコード指定をしている限り、こうした基盤クラッシュを永遠に拾えません！

---

## Step 2. 「広く拾って、既知のユーザー入力ミスだけ除外する」設計に変える

では、単に `"include_error_codes": []`（空にする＝全エラーコードを拾う）に変えるだけでよいでしょうか？
一度 `order_events_day2.jsonl` の中身を `inspect_logs.py` で確認してみましょう。

```bash
python3 05_playground/scripts/inspect_logs.py   05_playground/sample_logs/order_events_day2.jsonl   --env prod --level error --show-records
```

明細を見ると、本番の `error` ログの中にはシステム障害5件のほかに、以下の2件が混ざっています。
- `code=VALIDATION_ERROR`（お客様が郵便番号の桁数を間違えて入力した HTTP 400 エラー）
- `code=COUPON_EXPIRED`（お客様が有効期限切れのクーポンコードを入力した HTTP 400 エラー）

これらはシステムが正常にバリデーション（入力チェック）を働かせた結果なので、システム障害アラートから除外すべきです。

### `monitors/order_monitor.json` を書き換える
**「`include_error_codes` は空 `[]` にして未知の障害や `error_code: null` の基盤クラッシュもすべて網羅しつつ、対応不要と分かっている `VALIDATION_ERROR` と `COUPON_EXPIRED` だけを `exclude_error_codes` で除外する」** 設定に書き換えて保存します。

```json
{
  "monitor_name": "注文API 本番確定エラー監視",
  "service": "order-api",
  "env": "prod",
  "levels": ["error"],
  "only_final_failure": true,
  "include_error_codes": [],
  "exclude_error_codes": ["VALIDATION_ERROR", "COUPON_EXPIRED"],
  "notify_channel": "#alert-novamart-order",
  "title_template": "[CRITICAL][{{env}}] {{service}} 注文処理エラー",
  "body_template": "時刻: {{timestamp}} / ホスト: {{host}} / 詳細: {{message}}"
}
```

### もう一度シミュレータで検証！
```bash
python3 05_playground/scripts/evaluate_log_monitor.py   --rule monitors/order_monitor.json   --logs 05_playground/sample_logs/order_events_day2.jsonl
```

`✅ 正しく検知できた本番障害 : 5 / 5 件`、`⚠️ 不要な誤報 : 0 件`、`🚨 見逃した本番障害 : 0 件` と表示されれば完璧です！

---

## Step 3. コミットして Pull Request でマージする

```bash
python3 -m json.tool monitors/order_monitor.json
git add monitors/order_monitor.json
git commit -m "order-api監視をブラックリスト除外方式に変更し検知漏れを解消"
git push -u origin feature/fix-order-missed-alerts
```
GitHubでPRを作成・マージし、手元の `main` も `git checkout main && git pull origin main` で最新化しておきましょう。

---

## 🌟 チャレンジ課題

そもそもアプリケーション側のログ設計を改善できる立場だとしたら、`VALIDATION_ERROR`（郵便番号の入力ミス）や `COUPON_EXPIRED`（期限切れクーポン入力）は、ログの `"level"` を `"error"` のまま出すべきでしょうか？それとも `"info"` や `"warn"` に変えてもらうべきでしょうか？
「アプリ開発チームにどんなログ改善を提案すると運用がさらにシンプルになるか」を頭の中で考えてみましょう！

これで第5コマは完了です！次はログではなく「数値メトリクス（CPU・ディスク使用率）」の閾値設計を学びます。
