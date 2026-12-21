# 第3コマ：SnowSQL CLI 実践操作（ファイル実行・変数展開）とロード失敗履歴のメタデータ調査（約35分）

第2コマでSnowflake側に監視専用ユーザー `DD_MONITOR_USER` と公開鍵を登録しました。
第3コマでは、手元のターミナルから公式CLI **`snowsql`** を使って **パスワードなしのRSAキーペア認証** でログインし、Git管理された `.sql` ファイルを変数付きでバッチ実行して「データロード・バッチの失敗履歴」を調査します！

---

## Step 1. SnowSQL でキーペア認証の疎通確認を行う

`vol4-data-platform` 直下のターミナルで、`.env` を読み込んでから `snowsql` で現在のユーザー・ロール・ウェアハウスを表示するワンライナー（`-q`）を実行してみましょう！

### 🌐 Snowflake トライアル接続中の方
```bash
set -a && source .env && set +a

snowsql   -a "$SNOWFLAKE_ACCOUNT"   -u "$SNOWFLAKE_USER"   -r "$SNOWFLAKE_ROLE"   -w "$SNOWFLAKE_WAREHOUSE"   -d "$SNOWFLAKE_DATABASE"   --private-key-path "$SNOWFLAKE_PRIVATE_KEY_PATH"   -q "SELECT CURRENT_USER(), CURRENT_ROLE(), CURRENT_WAREHOUSE(), CURRENT_DATABASE();"
```
パスワードを一切聞かれずにテーブル形式で `DD_MONITOR_USER | DD_MONITOR_ROLE | MONITOR_XS_WH | NOVAMART_DWH` と返ってくれば、キーペア認証の開通成功です！（※もしエラーが出た場合は `[04_trouble/04_qa.md](../04_trouble/04_qa.md)` のQ4・Q5を確認してください。）

### 💻 SnowSQL 未導入・オフライン環境の方
同梱のローカル模擬DWH実行ツール `run_local_snowsql_sim.py` が、同じデータセットを内蔵SQLite上に自動生成して `snowsql` と同じように `-q` や `-f`、`-D` 変数置換を実行してくれます！
```bash
python3 05_playground/scripts/run_local_snowsql_sim.py   -q "SELECT 'DD_MONITOR_USER' AS CURRENT_USER, 'DD_MONITOR_ROLE' AS CURRENT_ROLE;"
```

---

## Step 2. 最小権限（読み取り専用）が効いているか安全テストする！

本当に `DD_MONITOR_ROLE` が本番データを壊せない安全なロールになっているか、わざと `DELETE` 文を投げて確かめてみましょう（トライアル接続中の方）。

```bash
snowsql   -a "$SNOWFLAKE_ACCOUNT"   -u "$SNOWFLAKE_USER"   -r "$SNOWFLAKE_ROLE"   -w "$SNOWFLAKE_WAREHOUSE"   -d "$SNOWFLAKE_DATABASE"   --private-key-path "$SNOWFLAKE_PRIVATE_KEY_PATH"   -q "DELETE FROM MART.DAILY_SALES_SUMMARY;"
```
**`Insufficient privileges to operate on table 'DAILY_SALES_SUMMARY'`**（権限不足で拒否！）と弾かれましたね。これで、万が一DatadogやSnowSQLの設定ミスがあっても本番データが消えることは絶対にありません。

---

## Step 3. `-f`（ファイル実行）と `-D`（変数置換）でバッチ失敗履歴を調査する

VS Codeで **`05_playground/sql/02_check_load_errors.sql`** を開いて中身を見てみましょう。

```sql
-- SnowSQL の変数置換（&target_schema）を使って直近のバッチ・ロード失敗履歴を集計するSQL
SELECT
     JOB_NAME,
    TARGET_TABLE,
    STATUS,
    ERROR_CODE,
    SUM(ERROR_ROWS) AS TOTAL_ERROR_ROWS,
    MAX(EXECUTED_AT) AS LAST_ERROR_AT
FROM &target_schema.BATCH_RUN_LOG
WHERE STATUS = 'FAILED'
GROUP BY JOB_NAME, TARGET_TABLE, STATUS, ERROR_CODE
ORDER BY LAST_ERROR_AT DESC;
```
SQLの中に **`&target_schema`** という変数が使われています。これにより、検証用スキーマと本番用スキーマをコマンド引数 `-D target_schema=OPS` だけで切り替えられます！

### 実行してみよう！
- **SnowSQL 接続中の方**：
  ```bash
  snowsql     -a "$SNOWFLAKE_ACCOUNT"     -u "$SNOWFLAKE_USER"     -r "$SNOWFLAKE_ROLE"     -w "$SNOWFLAKE_WAREHOUSE"     -d "$SNOWFLAKE_DATABASE"     --private-key-path "$SNOWFLAKE_PRIVATE_KEY_PATH"     -o variable_substitution=true     -D target_schema=OPS     -f 05_playground/sql/02_check_load_errors.sql
  ```
- **オフライン環境の方**：
  ```bash
  python3 05_playground/scripts/run_local_snowsql_sim.py     -D target_schema=OPS     -f 05_playground/sql/02_check_load_errors.sql
  ```

### 実行結果の読み解き
結果テーブルに、`load_inventory_csv` ジョブで `CSV_COLUMN_MISMATCH`（カラム数不一致）による失敗が記録されているのが一目で抽出できました！

> [!IMPORTANT]
> **座学②の復習：なぜ `SNOWFLAKE.ACCOUNT_USAGE` ではなくリアルタイム系テーブル/ビューを見るのか？**
> Snowflake全体の履歴ビュー `SNOWFLAKE.ACCOUNT_USAGE.COPY_HISTORY` や `QUERY_HISTORY` は最大45分〜3時間の反映タイムラグがあるため、「直近15分以内の失敗」を監視するクエリに使うと常に0件になってしまいます。リアルタイム監視用のSQLでは、今回のように反映遅延のない `INFORMATION_SCHEMA`（例：`INFORMATION_SCHEMA.COPY_HISTORY(...)`）やバッチ自身の実行ログテーブル（`OPS.BATCH_RUN_LOG`）を参照するのが鉄則です。

---

## 🌟 チャレンジ課題

SnowSQLには出力フォーマットをCSVやJSONに切り替える `-o output_format=csv` や `-o friendly=false`（起動バナーを消して結果だけ出す）という便利なオプションがあります。手元で `-o output_format=csv -o header=true -o timing=false -o friendly=false` を付けて実行し、綺麗なCSVデータとして標準出力に取り出せる動きを体験してみましょう！

これで第3コマは完了です。次の第4コマでは、いよいよDatadogのカスタムメトリクスに流し込むための「データ鮮度監視SQL」と「未処理キュー滞留監視SQL」を自分で書いてSnowSQLで試作します！
