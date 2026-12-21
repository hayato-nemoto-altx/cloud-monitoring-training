# 第4コマ：なぜアラートが鳴らない？「属性欠落ログ」の差分調査（約35分）

監視エンジニアにとって一番ヒヤッとする瞬間は、**「現場でエラーが起きていたのに、監視アラートが鳴らなかった（未検知）」** という調査依頼が来たときです。
第4コマでは、実際の現場事例をモデルにしたログデータを使って、**原因の切り分け ➔ 未検知期間と件数の集計 ➔ 他案件への波及影響チェック** までの一連のプロの調査手順を体験します！

---

## 📋 今回の模擬トラブル状況

ある日、`avalon` 案件の担当者からこんな調査依頼が届きました。

> 💬 **調査依頼**：「`avalon` 商用環境（`prd`）のEC2監視アラートについて、10月までは正常に検知できていたのに、11月〜12月中旬にかけてアラートがほとんど鳴っていませんでした。12月15日からはまた鳴り始めています。何が起きていたのか、見逃したアラートが何件あるか、他案件（`hubble`）にも影響がないか調べてください！」

現在、`avalon` 向けに組まれている監視モニターの条件は以下の通りです。
- **AVALON監視クエリ**：`account_tag:avalon AND env:prd AND status:error AND @event_object:Critical_*`

---

## Step 1. まずは `avalon` 商用環境のエラーログ全体を見る

`05_playground/sample_logs/ec2_events_oct_dec.jsonl` に、10月〜12月のイベントログが入っています。第3コマで使った `inspect_logs.py` で、`avalon` かつ `prd` かつ `error` のログを一覧表示してみましょう！

```bash
python3 05_playground/scripts/inspect_logs.py 05_playground/sample_logs/ec2_events_oct_dec.jsonl --account avalon --env prd --status error --show-records
```

画面に出た明細の `event_object=` の列を上から下へ目で追ってみてください！
- 10月5日〜10月24日のログには、`event_object=Critical_...` がちゃんと入っています。
- ところが **10月30日〜12月12日** のログの多くで、**`event_object=⚠️(キー欠落!)`** になっています！（11月10日の1件だけレガシー経路で入っており「まばらに欠落」しているリアルな状態です。）
- そして **12月15日以降** は再び `event_object=Critical_...` が復活しています。

> [!NOTE]
> **これが未検知の正体です！**
> AWS自体はエラーイベントを送り続けており、`status:error` も `alarm_name` も届いていました。しかし、途中で連携バックエンド側の不具合により `event_object` というキー自体が抜け落ちたため、`@event_object:Critical_*` を必須条件にしていた監視クエリをすり抜けてしまっていたのです。

---

## Step 2. 擬似モニターシミュレータで「未検知件数」を正確に集計する

原因が分かっただけで「キーが欠落していました！」と報告して終わるのは60点です。
運用現場が一番知りたいのは **「結局、商用環境でいつからいつまで、どのアラームを何件見逃していたのか？」** という正確な数字です。同梱の `simulate_monitor.py` を使って一発で集計しましょう！

```bash
python3 05_playground/scripts/simulate_monitor.py 05_playground/sample_logs/ec2_events_oct_dec.jsonl --account avalon --env prd --require-event-object "Critical_*"
```

### 実行結果の確認
```text
=== 監視クエリ判定シミュレーション ===
対象ファイル : ec2_events_oct_dec.jsonl
監視クエリ   : account_tag:avalon AND env:prd AND status:error AND @event_object:Critical_*
実エラー総数 : 13 件
  ✅ アラート発報（検知成功）: 6 件
  🚨 アラート未検知（見逃し）: 7 件

--- 🚨 未検知となったイベント一覧 ---
  ・2026-10-30T03:22:00Z | alarm/task=avalon-prd-ebs-office-80 | event_object=キー自体が欠落 | EBS usage exceeded 80% in office zone
  ・2026-11-06T05:11:00Z | alarm/task=avalon-prd-useradd-secure | event_object=キー自体が欠落 | User addition detected in secure zone
  ・2026-11-14T01:30:00Z | alarm/task=avalon-prd-useradd-office | event_object=キー自体が欠落 | User addition detected in office zone
  ・2026-11-22T14:05:00Z | alarm/task=avalon-prd-ebs-office-80 | event_object=キー自体が欠落 | EBS usage exceeded 80% in office zone
  ・2026-12-03T02:18:00Z | alarm/task=avalon-prd-useradd-secure | event_object=キー自体が欠落 | User addition detected in secure zone
  ・2026-12-08T10:40:00Z | alarm/task=avalon-prd-ebs-secure-80 | event_object=キー自体が欠落 | EBS usage exceeded 80% in secure zone
  ・2026-12-12T16:05:00Z | alarm/task=avalon-prd-useradd-office | event_object=キー自体が欠落 | User addition detected in office zone

--- 📊 未検知イベントの項目別集計（影響範囲レポート用） ---
  ・avalon-prd-ebs-office-80: 2 件
  ・avalon-prd-useradd-secure: 2 件
  ・avalon-prd-useradd-office: 2 件
  ・avalon-prd-ebs-secure-80: 1 件
```

これで、「2026/10/30〜2026/12/12の間に商用で計7件（内訳4種）の未検知が発生していた」という100点満点の定量エビデンスが揃いました！（なお、ファイル内には `11/29` に `stg` の欠落ログも1件混ざっていますが、`--env prd` で絞ったことで商用影響の7件だけを正確に切り出せています。）

---

## Step 3. 「他の案件（`hubble`）にも影響が出ていないか？」を横展開チェックする

もう1つ忘れてはいけないのが、同じ基盤に乗っている他案件への波及確認です。
まず `inspect_logs.py` で `hubble` のログを見てみましょう。

```bash
python3 05_playground/scripts/inspect_logs.py 05_playground/sample_logs/ec2_events_oct_dec.jsonl --account hubble --show-records
```

なんと、11月18日の `hubble` のエラーログでも **`event_object=⚠️(キー欠落!)`** が起きています！
「大変だ、Hubbleも未検知になっていたのでは！？」と思うかもしれませんが、ここでHubbleの監視クエリ定義を確認します。
- **Hubbleの監視クエリ**：`account_tag:hubble AND env:prd AND status:error`（※そもそも `@event_object` を監視クエリ条件に使っていない！）

`simulate_monitor.py` で `--require-event-object` を付けずに検証してみましょう。

```bash
python3 05_playground/scripts/simulate_monitor.py 05_playground/sample_logs/ec2_events_oct_dec.jsonl --account hubble --env prd
```

結果は **「実エラー総数: 2件 ／ ✅ 検知成功: 2件 ／ 🚨 未検知: 0件」** です！
つまり、依頼元には **「同じキー欠落事象自体はHubbleのイベントでも発生していましたが、Hubbleの監視クエリでは `event_object` を判定条件に使用していないため、未検知の影響は出ていませんでした」** と根拠付きで安心してもらえる報告ができます。これが現場で頼りにされるエンジニアの調査力です！

---

## 🌟 チャレンジ課題

今回の調査結果を忘れないうちに、自分のリポジトリに `notes/` フォルダを作り、`notes/lesson04_memo.md` というファイルを作って「未検知調査で見るべき3点セット（①いつから何が欠落したか ②商用での未検知期間と件数内訳 ③他案件のクエリ条件への波及有無）」を自分の言葉で5行ほどメモし、ブランチ作成 ➔ PR ➔ `main` マージで保存しておきましょう！

これで前半4コマが終了です！折り返しとなる第5コマからは、いよいよローカルAirflowを動かします。
