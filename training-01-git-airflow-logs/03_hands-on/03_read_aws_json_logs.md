# 第3コマ：AWS（CloudWatch / Lambda）イベントJSONを解剖する（約35分）

第3コマからは、いよいよ「監視の中身」に入ります。
Datadogなどの監視ツールは魔法で障害を見つけているわけではなく、AWSや各データ基盤から送られてくる **JSONデータの特定のキーと値** を見て判定しています。実際のイベントログを手元で解剖してみましょう！

---

## Step 1. CloudWatch Alarm と Lambda の生イベントJSONを見比べる

VS Codeで以下の2つのサンプルファイルを並べて開いてみてください。
- `05_playground/sample_logs/cloudwatch_alarm_sample.json`
- `05_playground/sample_logs/lambda_error_sample.json`

### 🔍 観察ポイント①：トップ階層（一番外側）の共通キー
どちらのファイルにも、監視の振り分けに使われる重要なラベルが付いています。
- `"source"`：どこから来たログか（`"amazon_cloudwatch"` や `"amazon_lambda"`）
- `"account_tag"`：どの案件・システムのログか（`"avalon"` や `"raizin"`）
- `"env"`：商用環境（`"prd"`）か、検証環境（`"stg"`）か
- `"status"`：重要度（`"error"` / `"warn"` / `"info"`）
- `"event_object"`：何の種類のイベントかを表す識別名（`"Critical_EBSStorageUsage_80"` など）

### 🔍 観察ポイント②：`detail` の中（入れ子構造）の情報
`cloudwatch_alarm_sample.json` の `"detail"` の中を見ると、さらに詳しい現場状況が入っています。
- `"instanceId": "i-0f91a82bc34d56e78"` ➔ どのEC2サーバーで起きたか
- `"currentValue": 84.3`, `"threshold": 80.0` ➔ 閾値80%に対して現在84.3%まで逼迫している

> [!TIP]
> 現場で監視通知メッセージを作るときは、ただ「エラーが起きました」と鳴らすのではなく、こうしたJSON内の値を使って **「どの案件（`account_tag`）の・どのサーバー（`instanceId`）が・何%になったか」** が一次保守メンバーに一目で伝わるように設計します。

---

## Step 2. 複数案件が混ざったログ（JSONL）を集計ツールで調べる

実際の監視基盤（`doq`）には、`hubble`・`hakuryuu`・`eigyo_dx`・`avalon`・`ulcan`・`raizin` など複数のシステムのログが毎秒まとめて流れ込んできます。
`05_playground/sample_logs/mixed_system_events.jsonl`（`.jsonl` は1行に1個ずつJSONが並んだログ形式です）を、同梱の調査スクリプトで分析してみましょう！

### ① まずは全体像を見る
VS Codeのターミナル（リポジトリの一番上のフォルダ）で以下を実行します。

```bash
python3 05_playground/scripts/inspect_logs.py 05_playground/sample_logs/mixed_system_events.jsonl
```

全16件のログの中に、どの `account_tag` が何件あり、`prd` と `stg` が何件ずつ混ざっているかが一瞬で集計されます。

### ② 「商用環境（`prd`）のエラー（`error`）だけ」を絞り込む
もしあなたが監視条件に `env:prd` を入れ忘れると、検証環境（`stg`）で開発者がテストしたエラーまで本番障害として通知されてしまいます。`--env prd` と `--status error` を付けて絞り込んでみましょう！

```bash
python3 05_playground/scripts/inspect_logs.py 05_playground/sample_logs/mixed_system_events.jsonl --env prd --status error --show-records
```

#### 実行結果の確認
```text
=== ログ集計結果: mixed_system_events.jsonl ===
全レコード数: 16 件 / 条件一致: 6 件

[account_tag 別件数]: {'avalon': 1, 'hubble': 2, 'eigyo_dx': 2, 'hakuryuu': 1}
[env 別件数]        : {'prd': 6}
[status 別件数]     : {'error': 6}
[キーの出現回数]    : {'timestamp': 6, 'source': 6, 'account_tag': 6, 'env': 6, 'status': 6, 'event_object': 6, 'message': 6, 'dag_id': 1, 'task_id': 1}

--- 一致したログ明細 ---
[01] 2026-10-20T02:10:19Z | avalon(prd) | error | event_object=Critical_UserAddExec_secure | Privileged user add command detected on secure host
[02] 2026-10-20T03:05:55Z | hubble(prd) | error | event_object=DataLoadTaskFailed | CSV column count mismatch on IF_ID=IF-0042
[03] 2026-10-20T04:01:33Z | eigyo_dx(prd) | error | event_object=BridgeSessionLimitExceeded | Active bridge sessions exceeded threshold (28 > 25)
[04] 2026-10-20T05:00:12Z | hubble(prd) | error | event_object=SnowflakeLoginFailed | Authentication failed for user SVC_BI_READER (invalid password)
[05] 2026-10-20T06:10:00Z | hakuryuu(prd) | error | event_object=ApiExecutorError | api-executor-error: upstream timeout from NEXUS endpoint
[06] 2026-10-20T09:15:40Z | eigyo_dx(prd) | error | event_object=OpenAnalyticsCsvBatchError | Error while importing CSV in open analytics batch
```

注目してほしいのは **`[キーの出現回数]`** の行です。
`timestamp` や `account_tag` は6件すべて（6回）に入っていますが、**`dag_id` と `task_id` は1回しか登場していません**（MWAAのログにしか付いていないキーだからです）。
このように「ログの送信元（`source`）によって持っているキーが違う」という感覚を掴んでおくことが、次の第4コマのトラブル調査で大いに役立ちます。

---

## Step 3. 特定の1案件だけに絞って確認する

今度は `--account hubble` を追加して、Hubbleのログ（検証・商用・警告すべて）だけを表示させてみましょう。

```bash
python3 05_playground/scripts/inspect_logs.py 05_playground/sample_logs/mixed_system_events.jsonl --account hubble --show-records
```

- `stg` のCPU 80%超過（テスト環境）
- `prd` のデータロードCSVカラム不一致エラー
- `prd` のSnowflakeログイン失敗エラー
- `prd` のMWAA CPU 70%警告（`warn`）

の4件が綺麗に見分けられましたね！

---

## 🌟 チャレンジ課題

`05_playground/scripts/inspect_logs.py` をVS Codeで開いて中身を覗いてみましょう（75行ほどのシンプルなPythonスクリプトです）。
もし余裕があれば、このスクリプトに **`--source` オプション（例：`--source amazon_lambda` でLambdaのログだけを絞り込む機能）** を数行足して動かしてみてください！（難しければコードを読んで「こうやってJSONのキーを取り出しているんだな」と眺めるだけでも十分です。編集した場合は最後に `git checkout -- 05_playground/scripts/inspect_logs.py` で元に戻すか、自分用ブランチにコミットしておきましょう。）

これで第3コマは完了です！次は現場で実際に起きた「アラート未検知ミステリー」に挑みます。
