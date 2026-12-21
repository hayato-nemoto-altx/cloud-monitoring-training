# 05_playground（Vol.4 ハンズオン用資材一式）

このフォルダには、Vol.4（第1コマ〜第7コマ）で使用するローカルAirflow環境、Snowflakeセットアップ＆監視用SQL、Datadog `custom_queries` 設定スターター、Terraform（カスタムメトリクス監視）コード、およびオフラインでも全コマを検証できるPythonスクリプト一式が格納されています。

## フォルダ構成

- `.env.example`：SnowSQL 接続用の環境変数テンプレート（第2コマで `vol4-data-platform/.env` にコピーして使用）
- `airflow/`：第1コマで使用するローカル Apache Airflow 環境（`docker-compose.yml` とサンプルDAG `novamart_daily_mart_etl.py`）
- `sql/`：第2〜4コマで使用する Snowflake 用 SQL ファイル
  - `01_setup_monitoring_role.sql`：監視専用 `XSMALL` ウェアハウス、検証用DWHテーブル（`RAW` / `MART` / `OPS`）、最小権限ロール、RSA公開鍵登録用SQL
  - `02_check_load_errors.sql`：SnowSQL の変数置換（`&target_schema`）を使ったバッチ失敗履歴調査SQL
  - `03_freshness_and_queue_metrics.sql`：マートテーブルのデータ鮮度（最終更新からの経過分数）監視SQL
- `datadog_conf/`
  - `snowflake_custom_queries_starter.yaml`：第5コマで修正する Datadog Snowflake インテグレーション `custom_queries` 設定スターター
- `terraform_starter/`：第6〜7コマで使用する Snowflake カスタムメトリクス監視用 Terraform（`DataDog/datadog` v4系）スターターコード一式
- `missions/vol4_capstone/`：第7コマ（Vol.4 総合演習）の要件定義書と本番リリース作業手順書（Runbook）テンプレート
- `scripts/`（すべて Python 3 標準ライブラリのみで動作・追加パッケージ不要）
  - `_mock_snowflake_db.py`：オフライン検証用の内蔵 SQLite 擬似 Snowflake DWH エンジン（`DATEDIFF` 関数・`RAW`/`MART`/`OPS` スキーマ再現）
  - `run_airflow_sim.py`：Docker が使えない環境向けの Airflow DAG / Task リトライ・失敗伝播シミュレータ（第1コマ）
  - `run_local_snowsql_sim.py`：SnowSQL 未導入・オフライン環境向けに `-q` / `-f` / `-D` 変数展開でSQLを実行するシミュレータ（第3・4・7コマ）
  - `validate_custom_queries.py`：`custom_queries` YAML定義とSQLを実行検証し、カラム順・型不一致・実行間隔コスト・高カーディナリティタグを検査するツール（第5・7コマ）
  - `inspect_vol4_submission.py`：Terraform HCL・監視SQL・`custom_queries`・リリース手順書（Runbook）・機密未混入を一括セルフチェックするツール（第6・7コマ）
