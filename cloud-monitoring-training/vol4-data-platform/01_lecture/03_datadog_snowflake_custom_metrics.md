# 座学③：Datadog × Snowflake カスタムクエリ設計（SQL結果からカスタムメトリクスへの変換）

DatadogのSnowflakeインテグレーションを有効にすると、クレジット消費量やストレージ容量などの「標準メトリクス」は自動で集まります。
しかし、現場で本当に監視したい **「売上マートテーブルの最終更新が何分遅れているか」「どのデータ連携インターフェース（IF）で取り込みエラーが何件起きているか」** といった業務固有の指標は、標準メトリクスには存在しません。

そこで活躍するのが、**DatadogからSnowflakeへ任意のSQL（カスタムクエリ）を定期実行し、その結果を「Datadogのカスタムメトリクス」として取り込む仕組み** です！

---

## 1. SQL の検索結果が「メトリクス」と「タグ」に化ける仕組み

Datadogの `custom_queries`（Webインテグレーションのカスタムクエリ画面、および設定YAMLフォーマット）では、**SQLの `SELECT` 文が返す各列（カラム）を、先頭から順番に「数値メトリクス」か「分類タグ」に割り当てます。**

### 具体例：テーブル別のデータ鮮度（最終更新からの経過分数）を測る場合

#### ① SnowSQL で検証した監視用 SQL
```sql
SELECT
    TABLE_SCHEMA,
    TABLE_NAME,
    DATEDIFF('minute', MAX(UPDATED_AT), CURRENT_TIMESTAMP()) AS FRESHNESS_DELAY_MIN,
    COUNT(*) AS RECORD_COUNT
FROM NOVAMART_DWH.MART.DAILY_SALES_SUMMARY
GROUP BY TABLE_SCHEMA, TABLE_NAME;
```

このSQLを実行すると、たとえば以下の **4列** の表が返ってきます。

| 1列目 (`TABLE_SCHEMA`) | 2列目 (`TABLE_NAME`) | 3列目 (`FRESHNESS_DELAY_MIN`) | 4列目 (`RECORD_COUNT`) |
| :--- | :--- | :--- | :--- |
| `MART` | `DAILY_SALES_SUMMARY` | `145` | `58920` |

#### ② Datadog 側の `custom_queries` マッピング定義（YAML表現）
```yaml
custom_queries:
  - metric_prefix: snowflake.novamart
    collection_interval: 900   # 900秒 = 15分に1回実行
    query: |
      SELECT
        TABLE_SCHEMA,
        TABLE_NAME,
        DATEDIFF('minute', MAX(UPDATED_AT), CURRENT_TIMESTAMP()) AS FRESHNESS_DELAY_MIN,
        COUNT(*) AS RECORD_COUNT
      FROM NOVAMART_DWH.MART.DAILY_SALES_SUMMARY
      GROUP BY TABLE_SCHEMA, TABLE_NAME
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
```

#### ③ Datadog 上に生成されるカスタムメトリクス！
- `snowflake.novamart.freshness.delay_minutes` ＝ **`145`**（付与タグ：`table_schema:MART`, `table_name:DAILY_SALES_SUMMARY`, `env:prod`, `dwh:novamart`）
- `snowflake.novamart.freshness.record_count` ＝ **`58920`**（同じタグが付与）

ここまで来れば、Vol.2・Vol.3で学んだ通り **`avg:snowflake.novamart.freshness.delay_minutes{env:prod} by {table_name} > 120`** というメトリクスモニターをTerraformで書くだけで、「どのテーブルの更新が120分以上止まっているか」を自在にアラート通知・ダッシュボード可視化できるようになります！

---

## 2. カスタムクエリ設計で絶対に失敗しない「4つの鉄則」

第5コマで実装するとき、以下の4点は必ずチェックします（同梱の検証スクリプトでも自動チェックされます！）。

### 鉄則①：`SELECT` の列数・順番と、`columns` の定義順を1ミリも違わず一致させる
Datadogは列名ではなく **「何列目か（位置・順番）」** でマッピングします。
- もしSQLが `SELECT TABLE_NAME, DELAY_MIN`（1列目が文字、2列目が数値）なのに、`columns` の1番目に `type: gauge`、2番目に `type: tag` と逆順に書いてしまうと、文字列 `"DAILY_SALES_SUMMARY"` を数値メトリクスに変換しようとしてエラーになり、**メトリクスが1件も送信されません！**
- 同様に、カスタムクエリでは何列返ってくるか分からなくなる **`SELECT *` は厳禁** です。必ず列名を明示します。

### 鉄則②：`type`（`gauge` / `count` / `tag`）を正しく選ぶ
- **`gauge`（ゲージ）**：その瞬間の状態値（上下する値）。経過分数、現在の未処理キュー滞留件数、テーブルサイズなどはすべて **`gauge`** を使います。
- **`count`**：実行間隔内の増分回数。
- **`tag`（タグ）**：数値を分類するラベル（テーブル名、スキーマ名、連携先コード、ステータス名など）。
  - ⚠️ **高カーディナリティ（タグ爆発）に注意！**：`order_id` や `user_id`、`timestamp` のように **何万通りもユニークな値が増え続ける列を `type: tag` にしてはいけません**。Datadogのカスタムメトリクス課金数が爆発してしまいます。タグにするのは「テーブル名（数十個）」「バッチ種別（数個）」のように種類が限られた列だけに絞ります。

### 鉄則③：`NULL` 対策（`COALESCE`）を入れておく
対象テーブルが0件だったときに `MAX(UPDATED_AT)` や `SUM(...)` が **`NULL`** を返すと、メトリクス欠損の原因になります。`COALESCE(..., 0)` などで数値が必ず返るように書くのが丁寧なSQL設計です。

### 鉄則④：実行間隔（`collection_interval`）とウェアハウスコストのバランスを取る
座学②で触れた通り、Snowflakeのウェアハウスは起動のたびに最低60秒分のクレジットを消費します。
- 日次や1時間おきに更新されるデータマートの鮮度監視であれば、1分おきにクエリを投げる必要はありません。**15分〜60分間隔（`900`〜`3600` 秒）** に設定し、1回の起動で必要なテーブル群を `GROUP BY` や `UNION ALL` でまとめて取得することで、ウェアハウス稼働時間を最小限に抑えられます。
