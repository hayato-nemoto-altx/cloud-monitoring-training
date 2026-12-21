# Vol.1 総仕上げミニ演習：日次売上集計バッチ `sales-report-batch` の監視設計

## 背景と依頼内容
NovaMartに新しく、毎日深夜に前日の売上データを集計してS3へ出力するバッチ **`sales-report-batch`**（AWS Lambda上で稼働）がリリースされることになりました。
過去数日分のテスト・本番稼働ログ（`sales_batch_logs.jsonl`）をもとに、**誤報ゼロ・検知漏れゼロ・受け手が即動ける通知文面** を備えた監視ルールファイル `monitors/sales_report_batch_monitor.json` を作成し、Pull Requestで提出してください。

---

## 満たすべき監視要件（全5項目）

1. **対象サービスと環境の分離**
   - `service` が `"sales-report-batch"` かつ、本番環境（`env: "prod"`）のログのみを監視対象とすること（`dev` や `stg` のエラーで発報させないこと）。
2. **重要度と自動リトライの考慮**
   - `level` が `"error"` のものだけを対象とし、一時的な通信瞬断で自動リトライ中（`retry.is_final_attempt: false`）のログでは発報させず、最終試行でも失敗した確定エラーのみ発報させること。
3. **想定内の業務スキップ事象の除外**
   - 深夜メンテナンス等で対象時間帯の注文が0件だった場合に出力される `"NO_ORDERS_IN_WINDOW"` はシステム障害ではなく正常仕様のため、アラート対象から除外（`exclude_error_codes`）すること。
4. **検知漏れの防止（ピンポイント指定の禁止）**
   - DB接続エラー、S3書き込み権限エラーだけでなく、`error_code` が `null` で出力される **AWS Lambda自体のメモリ不足（OutOfMemory）・タイムアウト強制終了** も漏れなく検知できるよう、`include_error_codes` は空配列 `[]` のままにすること。
5. **受け手がすぐ動ける通知テンプレート設計**
   - 送信先（`notify_channel`）は `"#alert-novamart-batch"` とすること。
   - `title_template` と `body_template` の中に `{{env}}`、`{{service}}`、`{{host}}`、`{{message}}`（必要に応じて `{{error_code}}` や `{{timestamp}}` も）を含め、受け取ったメンバーが最初に確認すべき **初動対応ステップ** を記載すること。
