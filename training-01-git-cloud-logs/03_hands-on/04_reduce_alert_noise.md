# 第4コマ：誤報（オオカミ少年アラート）をなくせ！環境分離とリトライ判定（約35分）

運用チームで最もよくある悩みの1つが **「アラートが毎日鳴りすぎて、どれが本当にヤバい障害なのか分からない（アラート疲れ）」** という問題です。
第4コマでは、決済サービス `payment-service` の初期監視ルールをシミュレータで診断し、**不要な誤報（ノイズ）をゼロにして本当の本番障害だけを100%射抜くチューニング** を行います！

---

## 📋 今回のシナリオ

`payment-service` の運用メンバーから、こんな悲鳴が上がりました。

> 💬 **相談内容**：「昨日1日で決済アラートが **13件** も鳴ったのですが、慌てて調査したら本当にシステム対応が必要だった障害は **4件だけ** で、残り9件は空振りでした。夜中に何度も誤報で起こされて限界なので、監視ルールを改善してほしいです！」

---

## Step 1. 現状の「うるさすぎる監視ルール」をシミュレータで診断する

まずは作業用ブランチを切り、現状の初期ルールを自分の `monitors/` フォルダへコピーします。

```bash
git checkout main
git pull origin main
git checkout -b feature/tune-payment-monitor
mkdir -p monitors
cp 05_playground/sample_configs/payment_monitor_noisy.json monitors/payment_monitor.json
```

同梱の評価シミュレータ `evaluate_log_monitor.py` を使って、昨日のログ（`payment_events_day1.jsonl`）に対して現状ルールを実行してみましょう！

```bash
python3 05_playground/scripts/evaluate_log_monitor.py   --rule monitors/payment_monitor.json   --logs 05_playground/sample_logs/payment_events_day1.jsonl
```

### 実行結果の確認
```text
=== 監視ルール評価結果: 決済サービス エラー監視（初期版） ===
評価ログ総数 : 15 件（うち本来検知すべき本番障害: 4 件）
アラート発報 : 13 件
  ✅ 正しく検知できた本番障害 : 4 / 4 件
  ⚠️ 不要な誤報（ノイズ）     : 9 件
  🚨 見逃した本番障害（漏れ） : 0 件

--- ⚠️ 誤報（ノイズ）の内訳：なぜ鳴らす必要がなかったか ---
  ・2026-11-01T01:15:10Z | env=dev | level=error | code=GATEWAY_TIMEOUT | 理由: 開発環境(dev)のテストエラー
  ・2026-11-01T01:20:40Z | env=stg | level=error | code=INVALID_MERCHANT_KEY | 理由: 検証環境(stg)のテストエラー
  ・2026-11-01T02:05:01Z | env=prod | level=warn | code=LATENCY_WARN | 理由: 一時的な応答遅延(warn)
  ・2026-11-01T02:30:12Z | env=prod | level=error | code=GATEWAY_TIMEOUT | 理由: 自動リトライ途中の失敗(1/3回目)
  ・2026-11-01T03:10:00Z | env=prod | level=error | code=CARD_DECLINED_BY_USER | 理由: ユーザー起因のカード限度額/有効期限エラー
  ...
```

誤報9件の理由を見ると、原因がきれいに4パターンに分かれていますね！
1. **開発・検証環境（`dev` / `stg`）のログ** まで拾ってしまっている（`"env": "*"` になっているため）
2. **一時遅延の警告（`warn`）** まで緊急アラートに含めている（`"levels": ["error", "warn"]` のため）
3. **自動リトライの途中（1/3回目、2/3回目）** で毎回鳴らしている（`"only_final_failure": false` のため）
4. **お客様のカード限度額超過・有効期限切れ（`CARD_DECLINED_BY_USER`）** というシステム故障ではない正常な決済拒否まで鳴らしている

---

## Step 2. 監視ルール `monitors/payment_monitor.json` をチューニングする

VS Codeで `monitors/payment_monitor.json` を開き、上記の4つのノイズ原因を除外するように書き換えて保存しましょう。

```json
{
  "monitor_name": "決済サービス 本番確定エラー監視",
  "service": "payment-service",
  "env": "prod",
  "levels": ["error"],
  "only_final_failure": true,
  "include_error_codes": [],
  "exclude_error_codes": ["CARD_DECLINED_BY_USER"],
  "notify_channel": "#alert-novamart-payment",
  "title_template": "[CRITICAL][{{env}}] {{service}} 決済エラー検知",
  "body_template": "エラーが発生しました: {{message}}"
}
```

### 書き換えたらもう一度シミュレータを実行！
```bash
python3 05_playground/scripts/evaluate_log_monitor.py   --rule monitors/payment_monitor.json   --logs 05_playground/sample_logs/payment_events_day1.jsonl
```

画面に以下が表示されたらチューニング大成功です！
```text
アラート発報 : 4 件
  ✅ 正しく検知できた本番障害 : 4 / 4 件
  ⚠️ 不要な誤報（ノイズ）     : 0 件
  🚨 見逃した本番障害（漏れ） : 0 件

🎉 パーフェクト！誤報ゼロ・検知漏れゼロの理想的な監視ルールです！
```

13件あったアラートが本当に危険な **4件（外部GWタイムアウト確定、決済履歴DB書き込み失敗、APIシークレット期限切れ、Lambda関数タイムアウト強制終了）だけ** に絞られました！

---

## Step 3. 変更をコミットして Pull Request でマージする

```bash
python3 -m json.tool monitors/payment_monitor.json
git add monitors/payment_monitor.json
git commit -m "payment-service監視の環境分離・リトライ制御・ユーザー起因エラー除外を追加"
git push -u origin feature/tune-payment-monitor
```
GitHubでPRを作成して `main` へマージし、手元でも `git checkout main && git pull origin main` を実行しておきましょう。

---

## 🌟 チャレンジ課題

`05_playground/sample_logs/payment_events_day1.jsonl` をVS Codeで開き、`03:45:22Z`、`03:45:25Z`、`03:45:29Z` の連続する3行の `"retry"` オブジェクトの中身を見比べてみましょう。
`attempt`（何回目の試行か）と `is_final_attempt`（これが最後の試行か）がどう変化しているか目で確認しておくと、実務でリトライ付きバッチやAPIを監視するときにとても役立ちます！

これで第4コマは完了です。次の第5コマでは、逆に「絞りすぎて本番障害を見逃してしまう罠」を解決します！
