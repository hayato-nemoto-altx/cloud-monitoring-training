# 第5コマ：Datadog カスタムクエリ（`custom_queries`）マッピング定義とメトリクス変換検証（約40分）

第4コマでSnowSQLを使って「4列の結果を返す2本の監視用SQL」を完成させました。
第5コマでは、これをDatadogのSnowflakeインテグレーション設定（`custom_queries`）へ組み込み、**SQLの各カラムをDatadogのカスタムメトリクス（`gauge`）とタグ（`tag`）へ1対1でマッピングする定義ファイル** を作成・検証します！

---

## Step 1. まずは「カラム順ズレ・高カーディナリティ」の失敗例を検査ツールで体験する

作業ブランチを作成し、わざと設計ミスが含まれているスターター設定を `datadog_work/snowflake_custom_queries.yaml` にコピーします。

```bash
git checkout main
git pull origin main
git checkout -b feature/vol4-datadog-custom-queries

mkdir -p datadog_work
cp 05_playground/datadog_conf/snowflake_custom_queries_starter.yaml datadog_work/snowflake_custom_queries.yaml
```

同梱の検証シミュレータ **`validate_custom_queries.py`** を実行してみましょう！このツールはYAML設定を読み込み、実際に内部のSQLエンジンでクエリを走らせて「Datadog側でメトリクス変換エラーや課金爆発が起きないか」を厳密に検査してくれます。

```bash
python3 05_playground/scripts/validate_custom_queries.py   --config datadog_work/snowflake_custom_queries.yaml
```

### 検出された問題点を確認！
スターターファイルには、実務でよくやってしまう3つのミスが入っていました。
1. **`collection_interval: 30`（30秒おき実行）**：Snowflakeのウェアハウス（最低60秒課金＋60秒アイドル停止）が一度も休めず24時間起動しっぱなしになり、クレジットを浪費してしまう設定ミス。
2. **`columns` の順番と `type` の不一致**：SQLの1列目が `TABLE_SCHEMA`（文字列）なのに、`columns` の1番目が `type: gauge`（数値メトリクス）になっていて型変換エラーが発生。
3. **SELECT列数と `columns` 要素数の不一致**：SQLは4列返しているのに `columns` に3つしか定義がない。

---

## Step 2. 第4コマの2本のSQLを正しく `custom_queries` にマッピングする

VS Codeで `datadog_work/snowflake_custom_queries.yaml` を開き、第4コマで検証した2本のSQL（データ鮮度監視＋キュー滞留監視）を正しくマッピングした以下の内容に書き換えて保存しましょう！

```yaml
# Datadog Snowflake Integration - Custom Queries 設定定義
custom_queries:
  # 1. MART主要テーブルのデータ鮮度（更新遅延分数）とレコード件数
  - metric_prefix: snowflake.novamart
    collection_interval: 900
    query: |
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
      FROM MART.INVENTORY_SNAPSHOT
    columns:
      - name: table_schema
        type: tag
      - name: table_name
        type: tag
      - name: freshness.delay_minutes
        type: gauge
      - name: freshness.record_count
        type: gauge
    tags:
      - env:prod
      - dwh:novamart

  # 2. RAW注文取り込みキューのチャネル別・ステータス別滞留メトリクス
  - metric_prefix: snowflake.novamart
    collection_interval: 900
    query: |
      SELECT
        SOURCE_CHANNEL,
        INGEST_STATUS,
        COUNT(*) AS BACKLOG_COUNT,
        COALESCE(DATEDIFF('minute', MIN(CREATED_AT), CURRENT_TIMESTAMP()), 0) AS OLDEST_AGE_MIN
      FROM RAW.ORDER_INGEST_QUEUE
      WHERE INGEST_STATUS IN ('PENDING', 'ERROR')
      GROUP BY SOURCE_CHANNEL, INGEST_STATUS
    columns:
      - name: source_channel
        type: tag
      - name: ingest_status
        type: tag
      - name: ingest_queue.backlog_count
        type: gauge
      - name: ingest_queue.oldest_age_minutes
        type: gauge
    tags:
      - env:prod
      - dwh:novamart
```

---

## Step 3. 検証シミュレータで生成されるカスタムメトリクスを確認する！

もう一度 `validate_custom_queries.py` を実行してみましょう。

```bash
python3 05_playground/scripts/validate_custom_queries.py   --config datadog_work/snowflake_custom_queries.yaml
```

エラーが **0件** になり、Datadogへ送信されるカスタムメトリクスの一覧が以下のように出力されます！
- `snowflake.novamart.freshness.delay_minutes`（タグ：`table_schema:MART, table_name:DAILY_SALES_SUMMARY, ...` / `table_name:INVENTORY_SNAPSHOT`）
- `snowflake.novamart.freshness.record_count`
- `snowflake.novamart.ingest_queue.backlog_count`（タグ：`source_channel:PARTNER_API, ingest_status:ERROR, ...`）
- `snowflake.novamart.ingest_queue.oldest_age_minutes`

### 🌐（任意）Datadog × Snowflake 両方の無料トライアルが有効な方へ
Datadog画面の **`Integrations` ➔ `Snowflake`** タイルを開き、第2コマで作った `DD_MONITOR_USER` / `DD_MONITOR_ROLE` / `MONITOR_XS_WH` と秘密鍵（`.p8`）を登録したうえで **`Custom Queries`** タブに同じSQL・カラム定義・間隔（15分）を登録すると、数分後に本物のDatadogの `Metrics > Explorer` 上でも `snowflake.novamart.*` がグラフ化されます！

---

## Step 4. PRを作成してセルフレビュー＆マージする

```bash
git status
git add datadog_work/snowflake_custom_queries.yaml
git commit -m "Vol.4 第5コマ：Snowflakeデータ鮮度・キュー滞留のDatadog custom_queries定義を追加"
git push -u origin feature/vol4-datadog-custom-queries
```
GitHub上でPRを作成し、`Files changed` に認証情報が含まれていないことをセルフレビューして自分で `main` へマージ（その後 `git checkout main && git pull origin main`）します。

---

## 🌟 チャレンジ課題

もし営業メンバーから「どの注文ID（`ORDER_ID`）がエラーになっているかDatadogのメトリクスタグで見たいので、`SELECT ORDER_ID, ...` にして `type: tag` に入れてほしい！」と頼まれたら、なぜ断って別の方法（SnowSQL調査やエラーログ出力）を提案すべきなのか、「カスタムメトリクスのカーディナリティ（ユニークなタグ組み合わせ数による課金と性能悪化）」の観点から1分で説明できるように整理してみましょう！

これで第5コマは完了です。次の第6コマでは、このカスタムメトリクスを監視する **Terraform モニター実装** を行います！
