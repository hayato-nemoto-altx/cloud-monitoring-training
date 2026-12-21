# 第3コマ：AWS（CloudWatch / Lambda / EC2）イベントJSONを解剖する（約30分）

第3コマからは、監視設計の土台となる **「ログの読み解き」** に入ります。
監視ツールは魔法で異常を知るのではなく、送られてくるJSONログの中の「どのキーがどんな値のときに鳴らすか」というルール通りに動いています。実際のAWSイベントとアプリケーションログを見比べて構造を掴みましょう！

---

## Step 1. CloudWatch Alarm と Lambda のイベントJSONを見比べる

VS Codeで以下の2つのサンプルファイルを開いて見比べてみてください。
- `05_playground/sample_logs/cloudwatch_alarm_sample.json`
- `05_playground/sample_logs/lambda_timeout_sample.json`

### 🔍 観察ポイント①：共通の識別キー
- `"env"`：本番（`"prod"`）か検証（`"stg"`）か開発（`"dev"`）か
- `"service"`：NovaMartのどのサービスか（`"inventory-worker"` / `"payment-service"`）
- `"source"`：ログの発生元（`"aws.cloudwatch"` / `"aws.lambda"` / `"app.log"`）
- `"host"`：対象のEC2インスタンスID（`"i-0f91..."`）やLambda関数名
- `"level"`：重要度（`"error"` / `"warn"` / `"info"`）

### 🔍 観察ポイント②：`lambda_timeout_sample.json` の `"error_code"` に注目！
`cloudwatch_alarm_sample.json` には `"error_code": "DISK_USAGE_HIGH"` という値が入っていますが、`lambda_timeout_sample.json` を見ると **`"error_code": null`** になっています！
これは故障ではなく、**「アプリが自分でエラーコードを出す前に、AWS Lambdaの実行時間上限（15秒）に達して基盤側が強制終了したため、エラーコードが存在しない」** というクラウド特有のリアルな挙動です。この特徴は第5コマの「検知漏れ防止」で重要な伏線になります！

---

## Step 2. 混合ログ（JSONL）を集計ツールで絞り込む

実際の監視基盤には、全環境・全サービスのログが1秒間に何百行も混ざって流れてきます。
`05_playground/sample_logs/novamart_mixed_logs.jsonl`（1行に1つのJSONが入ったログファイル）を、同梱の `inspect_logs.py` で調査してみましょう。

### ① まずはログ全体の内訳を集計する
VS Codeの統合ターミナルで以下を実行します。

```bash
python3 05_playground/scripts/inspect_logs.py 05_playground/sample_logs/novamart_mixed_logs.jsonl
```

全12件のログの中に、`prod`・`stg`・`dev` が何件ずつあり、どのサービスから出ているかが一目で分かります。

### ② 「本番環境（`prod`）のエラー（`error`）だけ」を抽出する
次に、`--env prod` と `--level error` を指定して明細を表示してみましょう。

```bash
python3 05_playground/scripts/inspect_logs.py 05_playground/sample_logs/novamart_mixed_logs.jsonl --env prod --level error --show-records
```

#### 実行結果の確認
```text
=== ログ集計結果: novamart_mixed_logs.jsonl ===
全レコード数: 12 件 / 条件一致: 4 件

[env 別件数]    : {'prod': 4}
[service 別件数]: {'inventory-worker': 1, 'order-api': 1, 'payment-service': 1, 'sales-report-batch': 1}
[level 別件数]  : {'error': 4}
[source 別件数] : {'aws.cloudwatch': 1, 'app.log': 1, 'aws.lambda': 2}

--- 一致したログ明細 ---
[01] 2026-10-20T02:10:19Z | prod | inventory-worker   | error | code=DISK_USAGE_HIGH | Disk usage reached 89.1% on /var/log
[02] 2026-10-20T03:05:55Z | prod | order-api          | error | code=DB_CONNECTION_TIMEOUT | Failed to acquire DB connection within 5,000ms
[03] 2026-10-20T04:01:33Z | prod | payment-service    | error | code=GATEWAY_UNAVAILABLE | Payment gateway returned HTTP 503 after 3 attempts
[04] 2026-10-20T06:10:00Z | prod | sales-report-batch | error | code=S3_UPLOAD_FAILED | Failed to write daily CSV to s3://novamart-reports-prod
```

もし `--env prod` を付けずに `--level error` だけで抽出すると、`dev` のクエリ実験エラーや `stg` の負荷試験エラーまで混ざって7件になってしまいます。まず最初に環境と重要度で切り分ける感覚を覚えておきましょう。

---

## Step 3. 特定サービスの時系列の動きを追う

今度は `--service payment-service` で決済サービスのログだけを時系列に並べて見てみましょう。

```bash
python3 05_playground/scripts/inspect_logs.py 05_playground/sample_logs/novamart_mixed_logs.jsonl --service payment-service --show-records
```

`02:30:00Z` に一度 `warn`（応答遅延によるリトライ1回目予約）が出ていますが、わずか2秒後の `02:30:02Z` に `info`（リトライ2回目で決済成功！）と記録されています。一方、`04:01:33Z` は3回試行しても復旧せず `error` になっています。
この「自動リトライの途中経過」と「最終的な失敗」の見分け方を、次の第4コマで監視ルールに落とし込みます！

---

## 🌟 チャレンジ課題

`inspect_logs.py` の `--source` オプションを使って、**AWS Lambda（`aws.lambda`）から出力されたログだけ** を抽出するコマンドを自分で組み立てて実行してみましょう！（ヒント：`python3 05_playground/scripts/inspect_logs.py --help` を実行すると使えるオプション一覧が見られます。）

これで第3コマは完了です！第4コマでは「鳴りすぎて誰も見なくなったアラート」を劇的に改善します。
