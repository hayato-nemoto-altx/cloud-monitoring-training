# 第4コマ：SnowSQLで試作する実践監視クエリ（データ鮮度遅延＆未処理キュー滞留の数値化）（約40分）

Datadogのカスタムクエリ機能を使いこなす最大のコツは、**「いきなりDatadogの設定画面にSQLを書き込まないこと」** です。先に手元の **SnowSQL**（またはローカル模擬DWH）でSQLを実行し、**「返ってくる列の順番・型（文字列タグか数値か）・NULLにならないか」** を完璧に固めてからDatadogへ載せます。

第4コマでは、データ基盤監視の2大定番テーマである **①テーブルのデータ鮮度（最終更新からの経過分数）監視SQL** と **②取り込みキューのエラー・未処理滞留件数監視SQL** を作成して検証します！

---

## Step 1. 作業ブランチを切り、スターターSQLを確認する

```bash
git checkout main
git pull origin main
git checkout -b feature/vol4-snowsql-monitoring-queries

mkdir -p sql_work
cp 05_playground/sql/03_freshness_and_queue_metrics.sql sql_work/mart_freshness.sql
```

VS Codeで `sql_work/mart_freshness.sql` を開いて中身を確認しましょう。

```sql
-- 監視クエリ①：MARTスキーマ主要テーブルのデータ鮮度（最終更新からの経過分数）と総件数
SELECT
    'MART' AS TABLE_SCHEMA,
    'DAILY_SALES_SUMMARY' AS TABLE_NAME,
    COALESCE(DATEDIFF('minute', MAX(UPDATED_AT), CURRENT_TIMESTAMP()), 99999) AS FRESHNESS_DELAY_MIN,
    COUNT(*) AS RECORD_COUNT
FROM MART.DAILY_SALES_SUMMARY
UNION ALL
SELECT
    'MART' AS TABLE_SCHEMA,
    'INVENTORY_SNAPSHOT' AS TABLE_NAME,
    COALESCE(DATEDIFF('minute', MAX(UPDATED_AT), CURRENT_TIMESTAMP()), 99999) AS FRESHNESS_DELAY_MIN,
    COUNT(*) AS RECORD_COUNT
FROM MART.INVENTORY_SNAPSHOT;
```

### 🔍 このSQLの設計が優れている3つの理由
1. **1回のクエリ実行で複数テーブルの鮮度をまとめて取得（`UNION ALL`）**：テーブルが5個あっても1回のウェアハウス起動（数ミリ秒）でまとめて計算できるため、Snowflakeのクレジットを節約できます。
2. **`COALESCE(..., 99999)` による空テーブル対策**：もし誤ってテーブルが全件クリア（0行）になったとき、`MAX(UPDATED_AT)` が `NULL` になってアラートをすり抜けるのを防ぎ、`99999` 分（即アラート発報！）として確実に検知します。
3. **列の役割が明確**：1〜2列目（`TABLE_SCHEMA`, `TABLE_NAME`）が **分類用の文字列（➔ Datadogの `tag`）**、3〜4列目（`FRESHNESS_DELAY_MIN`, `RECORD_COUNT`）が **監視したい数値（➔ Datadogの `gauge`）** と綺麗に並んでいます。

---

## Step 2. SnowSQL で鮮度監視クエリを実行し、異常テーブルを特定する

さっそく `sql_work/mart_freshness.sql` を実行してみましょう！

- **SnowSQL 接続中の方**：
  ```bash
  set -a && source .env && set +a
  snowsql     -a "$SNOWFLAKE_ACCOUNT" -u "$SNOWFLAKE_USER" -r "$SNOWFLAKE_ROLE"     -w "$SNOWFLAKE_WAREHOUSE" -d "$SNOWFLAKE_DATABASE"     --private-key-path "$SNOWFLAKE_PRIVATE_KEY_PATH"     -f sql_work/mart_freshness.sql
  ```
- **オフライン環境の方**：
  ```bash
  python3 05_playground/scripts/run_local_snowsql_sim.py -f sql_work/mart_freshness.sql
  ```

結果を見ると、`DAILY_SALES_SUMMARY` の `FRESHNESS_DELAY_MIN` は `15` 分前後（正常）なのに対し、**`INVENTORY_SNAPSHOT` は `300` 分以上更新が止まっている（鮮度遅延発生！）** ことが数値としてハッキリ現れました！

---

## Step 3. 2本目の監視SQL「注文取り込みキューのチャネル別滞留・エラー件数」を書く

次に、`RAW.ORDER_INGEST_QUEUE` テーブル（各販売チャネル `SOURCE_CHANNEL` ごとの注文取り込み待ち・エラー状態を管理しているテーブル）を集計する **`sql_work/ingest_queue_backlog.sql`** を新規作成します。

以下の要件を満たすSQLを `sql_work/ingest_queue_backlog.sql` に書いて保存しましょう。
- 1列目：`SOURCE_CHANNEL`（販売チャネル名：`WEB` / `MOBILE_APP` / `PARTNER_API` ➔ のちに `tag` にします）
- 2列目：`INGEST_STATUS`（状態：`PENDING` / `ERROR` ➔ のちに `tag` にします）
- 3列目：`BACKLOG_COUNT`（該当レコード件数 `COUNT(*)` ➔ のちに `gauge` メトリクスにします）
- 4列目：`OLDEST_AGE_MIN`（最も古いレコードの滞留分数 `COALESCE(DATEDIFF('minute', MIN(CREATED_AT), CURRENT_TIMESTAMP()), 0)` ➔ のちに `gauge` メトリクスにします）
- `WHERE INGEST_STATUS IN ('PENDING', 'ERROR')` で未完了分だけに絞り、`GROUP BY SOURCE_CHANNEL, INGEST_STATUS` で集計する（※何万件もある `ORDER_ID` をそのままSELECTするとタグ爆発するので絶対に `GROUP BY` で集約します！）。

```sql
SELECT
    SOURCE_CHANNEL,
    INGEST_STATUS,
    COUNT(*) AS BACKLOG_COUNT,
    COALESCE(DATEDIFF('minute', MIN(CREATED_AT), CURRENT_TIMESTAMP()), 0) AS OLDEST_AGE_MIN
FROM RAW.ORDER_INGEST_QUEUE
WHERE INGEST_STATUS IN ('PENDING', 'ERROR')
GROUP BY SOURCE_CHANNEL, INGEST_STATUS
ORDER BY SOURCE_CHANNEL, INGEST_STATUS;
```

書けたら SnowSQL（または `run_local_snowsql_sim.py -f sql_work/ingest_queue_backlog.sql`）で実行し、**4つの列（文字列2列＋数値2列）** がエラーなく返ってくることを確認してください！

---

## Step 4. 作成した2本の監視SQLをコミットしてセルフマージする

```bash
git status
git add sql_work/mart_freshness.sql sql_work/ingest_queue_backlog.sql
git commit -m "Vol.4 第4コマ：データ鮮度監視および取り込みキュー滞留監視SQLを追加"
git push -u origin feature/vol4-snowsql-monitoring-queries
```
GitHub上でPRを作成し、`Files changed` でパスワードやアカウント固有情報が書かれていないことをセルフレビューして自分で `main` へマージ（その後 `git checkout main && git pull origin main`）します。

---

## 🌟 チャレンジ課題

もし `RAW.ORDER_INGEST_QUEUE` の中の `ERROR` がすべて解消されて **`0` 件** になったとき、上の `GROUP BY` クエリは0行（結果なし）を返します。Datadog側でモニターを作るとき、「結果行が返ってこなくなった（No Data）＝エラー0件で正常」として扱うには、`notify_no_data` オプションを `true` と `false` のどちらにすべきか考えてみましょう！（答え：`false` です。逆に第1の `mart_freshness.sql` は常にテーブルごとに1行返ってくるため、もしそちらがNo Dataになったら接続異常として検知できます！）

これで第4コマは完了です。次の第5コマでは、今作った2本のSQLを **Datadogの `custom_queries` 定義** にマッピングしてカスタムメトリクスへと変換します！
