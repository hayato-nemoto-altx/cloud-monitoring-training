# 第7コマ：計画メンテの静観設定（Downtimeスコープ事故防止）と Log Explorer 異常切り分け（約35分）

実務の監視運用で非常に重要な2つのオペレーションを1コマで体験します。
前半は **「計画メンテナンス中のサーバー1台だけを静観（Downtime）し、他の本番サーバーの監視は止めない安全なスコープ制御」**、後半は **「カナリアリリース後に発生したエラーの原因バージョン・ホストを Log Explorer で60秒以内に特定する切り分け技術」** です！

---

## 前半：Downtime（静観設定）で「本番全体ミュート事故」を防ぐ

### 📋 シナリオ
本日これから30分間、本番サーバーのうちメンテナンス用の1台 **`prod-order-maint-01`** だけにOSパッチを当てて再起動します。
再起動中に `prod-order-maint-01` が出すエラー通知は止めたいですが、**稼働中の本番機 `prod-order-01` で障害が起きたら絶対にアラートを鳴らさなければなりません。**

### Step 1. スコープと終了時刻を絞った Downtime を設定する
1. 左メニューの **`Monitors` ➔ `Manage Downtimes`**（または `Monitors > Downtimes`）を開き、右上の **`Schedule Downtime`** をクリックします。
2. **1. Choose what to silence（静観対象モニターの選択）**
   - `By Monitor Name` を選び、第6コマで作成した `[NovaMart][prod] ... 本番確定エラー監視` を選択します。
   - **★最重要項目：`Group Scope`（対象スコープ）** に **`host:prod-order-maint-01`** を入力します！
     > [!WARNING]
     > ここを空欄（All）のまま保存すると、`order-api` や `payment-service` を含む **本番全サーバーの監視が止まる大事故** になります。必ず `host:prod-order-maint-01` だけに絞られていることを指差し確認してください！
3. **2. Schedule（期間設定：必ず自動終了時刻を入れる！）**
   - `One Time` を選び、開始時刻は現在時刻、**終了時刻（End）は必ず「30分後（または1時間後）」** に設定します（無期限ミュートの放置防止）。
4. Message欄に `OSパッチ適用のため prod-order-maint-01 のみ一時静観` とメモを入れ、**`Schedule`**（保存）を押します。

### Step 2. メンテ機と稼働機の両方にエラーを送って検証する！
ターミナルで `maint_downtime_test` シナリオを実行します。このスクリプトは、メンテ中の `prod-order-maint-01` に4件、通常稼働中の `prod-order-01` にも4件のエラーを同時に送信します。

```bash
python3 05_playground/scripts/send_datadog_logs.py --scenario maint_downtime_test
```
*(※オフライン環境の方は、`--dry-run --save-jsonl tmp_out/maint.jsonl` で保存後、`python3 05_playground/scripts/simulate_pipeline_offline.py --logs tmp_out/maint.jsonl --downtime-scope host:prod-order-maint-01` を実行すると、`prod-order-maint-01` だけが `🔇 [MUTED by Downtime]` になり、`prod-order-01` が `🚨 [ALERT 発報!]` になる動きを確認できます！)*

1〜3分後に第6コマのモニター詳細画面を見ると：
- `host:prod-order-maint-01` にはベルに斜線が入った **Muted（静観中）** アイコンが付き、不要な通知が抑止されています。
- 一方、**`host:prod-order-01` はしっかり赤色の `ALERT` として発報・通知** されました！これがプロの変更管理です。

---

## 後半：Log Explorer のファセット集計で「犯人デプロイ」を60秒で突き止める

### 📋 シナリオ
「`payment-service` で決済503エラーが出始めている！外部決済会社の障害なのか、それとも一部のサーバーや新バージョンの不具合なのか至急切り分けてほしい！」と調査依頼が飛び込んできました。

### Step 3. 調査用ログを送信して Log Explorer で切り分ける
まずターミナルで `version_regression` シナリオ（14件のログ）を送信します。

```bash
python3 05_playground/scripts/send_datadog_logs.py --scenario version_regression
```

1分ほど待って **`Logs` ➔ `Explorer`** を開き、検索バーに **`service:payment-service env:prod`** と入力します。

1. **ホスト別の偏りを見る**：左サイドバーの `Host` ファセット（一覧に出ていない場合はログを1つ開いて `host` や `@app_version` をクリック ➔ `Filter` または `Group by`）を見てみましょう。
   - `prod-pay-01` と `prod-pay-02` はすべて青色の `INFO`（正常・応答200ms前後）です。
   - エラー（`PAY_GW_503`・応答5,300ms超え）を出しているのは **`prod-pay-03` の1台だけ** です！
2. **バージョン別の差分を見る**：エラーログをクリックしてカスタム属性 **`app_version`** を見てみましょう。
   - 正常な `01`・`02` 号機は `"app_version": "v2.4.0"` なのに対し、エラーを出している `03` 号機だけが **`"app_version": "v2.5.0"`（カナリアリリース版）** になっています！

わずか1分で「外部決済会社の全面障害ではなく、`prod-pay-03` に先行配備された `v2.5.0` 特有のTLSハンドシェイク不具合であるため、直ちに `v2.4.0` へ切り戻すべき」という根拠100%の一次切り分けが完了しました！

---

## 🌟 チャレンジ課題

Log Explorer の検索バーのすぐ下にある表示切替タブで、標準の `List`（一覧）から **`Timeseries`（グラフ）** または **`Patterns`（類似ログ自動集約）** に切り替えてみましょう。さらに `Group by` に `@app_version` や `host` を指定すると、どのバージョンからエラーの柱が立っているかが視覚的なグラフで一発で分かります！

いよいよ次はVol.2の最終回、第8コマ（総仕上げミニ演習＆Vol.3への橋渡し）です！
