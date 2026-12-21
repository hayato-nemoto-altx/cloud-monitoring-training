# 第6コマ：Multi Alert（by service,host）と条件分岐テンプレートによるLog Monitor構築（約40分）

いよいよVol.1で学んだ「誤報ゼロ・検知漏れゼロの監視設計」と、Vol.2の第4・5コマで作った「ログパイプライン＆マスター付与」を1つに結晶させ、Datadog上に本番品質の **Log Monitor** を構築します！

---

## Step 1. Datadog で Log Monitor の新規作成画面を開く

左メニューの **`Monitors` ➔ `New Monitor`** をクリックし、一覧から **`Logs`** を選択します。

---

## Step 2. 検索クエリと Multi Alert（グルーピング）を設定する

### ① Define the search query（誤報を弾き、本番確定エラーだけを拾う）
検索クエリ入力欄に、以下の条件を入力します。

```text
source:(novamart-app OR novamart-legacy) env:prod status:error -@error_code:(VALIDATION_ERROR OR COUPON_EXPIRED OR CARD_DECLINED_BY_USER) -@retry.is_final_attempt:false
```

Vol.1で学んだ設計原則がすべて詰まっていることを確認しましょう！
- `env:prod`：開発・検証環境（`dev` / `stg`）のテストエラーを完全に除外
- `status:error`：一時警告（`warn`）を除外
- `-@error_code:(...)`（先頭のマイナス `-` は除外の意味！）：特定のエラーコード1個に決め打ちせず、**既知のユーザー入力ミスだけをブラックリスト除外** することで未知の障害や基盤クラッシュの検知漏れを防止
- `-@retry.is_final_attempt:false`：自動リトライ途中の失敗を除外し、最終失敗のみを検知

### ② Group by（★超重要：Multi Alert にする！）
クエリの下にある集計・グルーピング設定（`Track / Group by` または `Alert grouping`）を設定します。
- 評価期間（Evaluate over）：**`past 5 minutes`**（直近5分間の合計件数 `count`）
- グルーピング（Group by）：**`service`** と **`host`** の2つを選択します。
  - これにより自動的に **Multi Alert** モードに切り替わり、「どのサービスの・どのホストでエラーが起きたか」の組み合わせごとに独立してアラートが管理されます（1つのサービスが障害中でも、別サービスの障害が握り潰されません！）。

### ③ Set alert conditions（2段階閾値の設定）
- **Alert threshold**：`above or equal to (>=)` **`3`**（5分間で3件以上の確定エラーが出たら緊急発報）
- **Warning threshold**：`above or equal to (>=)` **`1`**（1〜2件の段階では予兆Warningとして記録）

---

## Step 3. 条件分岐とマスター情報を埋め込んだ通知文面を書く

**Configure notifications & automations**（Say what's happening）欄に、以下のタイトルと本文を設定します。

- **Monitor Name（タイトル）**：
  ```text
  [NovaMart][prod] {{service.name}} ({{host.name}}) 本番確定エラー監視
  ```

- **Notification Message（本文）**：
  ```text
  {{#is_alert}}
  🚨【緊急障害】本番環境の {{service.name}} (ホスト: {{host.name}}) で確定エラーが多発しています（直近5分間で {{value}} 件）。

  ■ エラーコード: {{log.attributes.error_code}}
  ■ 担当チーム  : {{log.attributes.owner_team}}
  ■ 初動対応ガイド:
  {{log.attributes.runbook_hint}}
  1. 直近1時間以内のデプロイ・設定変更有無を確認してください
  2. Log Explorerで対象ホストの前後ログを確認してください
  {{/is_alert}}

  {{#is_warning}}
  ⚠️【予兆警告】本番環境の {{service.name}} (ホスト: {{host.name}}) で確定エラーが発生しました（{{value}} 件）。継続するか注視してください。
  {{/is_warning}}

  {{#is_recovery}}
  ✅【復旧完了】{{service.name}} (ホスト: {{host.name}}) のエラー発生が収束しました。
  {{/is_recovery}}
  ```
  - *(※もし自分のメールアドレス宛に発報メールが届く様子も体験したい場合は、本文末尾で `@` を打つと自分の登録メールアドレスを候補から選べます。後ほど第8コマでJSONエクスポートする際は自動マスクツールで匿名化するので安心してください！)*
  - 下部の **Tags**（Monitor Tags）欄に `project:novamart` と `env:prod` を追加し、一番下の **`Create`**（または `Save`）を押します！

---

## Step 4. テスト発報ログを送信して、本当に鳴るか＆誤報を弾くか検証する！

作ったモニターはテスト発報させて初めて完成です。ターミナルで `burst_prod_error` シナリオを実行しましょう！

```bash
python3 05_playground/scripts/send_datadog_logs.py --scenario burst_prod_error
```

このシナリオは同時に以下の6件のログを送り込みます。
1. `env:prod`, `service:order-api`, `host:prod-order-02`, `DB_CONNECTION_TIMEOUT` × **4件**（➔ **Alert発報するはず！**）
2. `env:prod`, `service:order-api`, `host:prod-order-01`, `VALIDATION_ERROR` × **1件**（➔ **ユーザー入力ミスなので無視されるはず！**）
3. `env:stg`, `service:order-api`, `host:stg-order-01`, `DB_CONNECTION_TIMEOUT` × **1件**（➔ **検証環境なので無視されるはず！**）

*(※オフライン環境の方は、`--dry-run --save-jsonl tmp_out/burst.jsonl` で保存後、`python3 05_playground/scripts/simulate_pipeline_offline.py --logs tmp_out/burst.jsonl` を実行して判定結果を確認してください！)*

### 画面で確認（送信後1〜3分ほど待ちます）
`Monitors ➔ Manage Monitors` から今作ったモニターを開いてみてください！
- **`service:order-api, host:prod-order-02`** のグループだけが真っ赤な **`ALERT`** 状態になり、`stg-order-01` や `prod-order-01`（`VALIDATION_ERROR`）では一切誤報が鳴っていないことが確認できます！
- さらにモニター画面下のイベント履歴（Events）を開くと、`{{service.name}}` や Reference Table 由来の `platform-db-team`・`RDS接続数上限と直近のスロークエリを確認してください` が美しく差し込まれた通知メッセージが生成されています！

---

## 🌟 チャレンジ課題

5分ほど何もログを送らずに待っていると、直近5分間のエラー件数が `0` 件に戻り、モニターの状態が赤の `ALERT` から緑の **`OK`（Recovered）** に自動で切り替わります。そのとき `{{#is_recovery}}` に書いた復旧メッセージがイベント履歴に記録される様子もぜひ確認してみてください！

これで第6コマは完了です。次の第7コマでは「計画メンテナンス中に特定ホストだけを安全にミュートするDowntime設定」と「Log Explorerでの高速障害切り分け」を実践します！
