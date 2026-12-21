# 【Vol.4 データ基盤監視＆総合演習編】Airflow × Snowflake（SnowSQL）× Datadogカスタムメトリクス

ようこそ！このフォルダ（`vol4-data-platform/`）は、`cloud-monitoring-training` 全4部作カリキュラムの最終巻となる **第4巻（Vol.4）** です（全体トップは `[../README.md](../README.md)`）。

Webアプリやサーバーの監視（Vol.1〜Vol.3）と比べ、データ基盤（バッチ処理・DWH・BI連携）の監視には **「サーバーは元気に動いているのに、中身の売上データが昨日のまま更新されていない（データ鮮度遅延）」「一部のジョブだけリトライ上限を超えて後続集計が止まっている」** といった特有の難しさがあります。

本巻では、**Apache Airflow** によるワークフロー監視、**Snowflake × SnowSQL** による監視用SQLの開発・キーペア認証、そして **DatadogからSnowflakeへカスタムクエリを投げてカスタムメトリクスを取得・Terraform監視する一連の実装と手順書作成** までを自走・セルフチェック完結で仕上げます。

---

## 📚 全4部作ロードマップと現在地

| 巻 | フォルダ | テーマ | 利用環境 |
| :--- | :--- | :--- | :--- |
| **Vol.1** | `vol1-cloud-logs/` | Git＆クラウドログ監視基礎編 | ローカルPC・GitHub・Python 3 |
| **Vol.2** | `vol2-datadog-iac/` | IaC基礎＆Datadog実践監視編 | Terraform CLI ＋ Datadog 14日間無料トライアル前半 |
| **Vol.3** | `vol3-terraform-ops/` | Terraform×Datadogチーム運用編 | GitHub × Terraform CLI × Datadog無料トライアル後半 |
| **👉 Vol.4（本作）** | `vol4-data-platform/` | **データ基盤監視＆総合演習編** | Docker（Airflow）＋ **SnowSQL** ＋ **Snowflake 30日間無料トライアル** |

> [!TIP]
> **Docker制限やトライアル期限切れの環境でも最後まで完走できます！**
> 社内PCの制限でDockerやSnowSQLが導入できない場合や、無料トライアル期間外でも同じ学習ができるよう、Python標準ライブラリ（内蔵 `sqlite3` 等）だけで動く **Airflow挙動シミュレータ** と **監視SQL＆Datadogカスタムメトリクス変換シミュレータ** を同梱しています。

---

## ⏱️ 演習の進め方

- **コマンドを実行する前のルール**：ターミナルで必ずこの巻のフォルダ（`cd vol4-data-platform`）に移動してから作業を進めてください。
- **1コマ 35〜45分程度 × 全7コマ** で構成されています。
- Pull Request（PR）はすべて **同梱の自動検証スクリプト＋GitHubの `Files changed` 画面でのセルフレビュー＆セルフマージ** で完結します。

---

## 🗂️ 資料の目次

1. **[はじめに（Vol.4の目的・ゴール・NovaMartデータ基盤の全体像）](./00_intro/00_README.md)**
2. **座学編（まずはデータ基盤監視の仕組みを掴もう）**
   - [2-1. ワークフロー管理（Airflow）の「DAG」と「Task」・失敗伝播と監視粒度](./01_lecture/01_airflow_batch_monitoring.md)
   - [2-2. Snowflake の基礎知識（ウェアハウス課金・メタデータ遅延）と SnowSQL・キーペア認証](./01_lecture/02_snowflake_and_snowsql_basics.md)
   - [2-3. Datadog × Snowflake カスタムクエリ設計（SQL結果からカスタムメトリクスへの変換）](./01_lecture/03_datadog_snowflake_custom_metrics.md)
3. **[環境構築編（Docker・SnowSQL・RSA鍵生成ツールの準備）](./02_setup/01_environment.md)**
4. **実践ハンズオン編（全7コマ）**
   - [第1コマ：ローカルAirflowで体験する「DAG失敗」と「Task失敗・リトライ」の監視設計（約35分）](./03_hands-on/01_airflow_dag_and_task_monitoring.md)
   - [第2コマ：Snowflake 30日間無料トライアル開設・最小権限モニタリングロール・RSAキーペア認証（約40分）](./03_hands-on/02_snowflake_trial_and_keypair_role.md)
   - [第3コマ：SnowSQL CLI 実践操作（ファイル実行・変数展開）とロード失敗履歴のメタデータ調査（約35分）](./03_hands-on/03_snowsql_cli_and_load_history.md)
   - [第4コマ：SnowSQLで試作する実践監視クエリ（データ鮮度遅延＆未処理キュー滞留の数値化）（約40分）](./03_hands-on/04_snowsql_monitoring_queries.md)
   - [第5コマ：Datadog カスタムクエリ（`custom_queries`）マッピング定義とメトリクス変換検証（約40分）](./03_hands-on/05_datadog_custom_queries_mapping.md)
   - [第6コマ：Snowflakeカスタムメトリクス監視のTerraform実装とパイプライン波及整理（約35分）](./03_hands-on/06_custom_metric_terraform_monitor.md)
   - [第7コマ：Vol.4 総合演習（在庫マート監視SQL・カスタムメトリクス定義・Terraform・変更手順書作成）（約45分）](./03_hands-on/07_vol4_capstone_mission.md)
5. **[Q&A・駆け込み寺（よくあるエラーと対処法）](./04_trouble/04_qa.md)**
6. **[ハンズオン資材置き場（05_playground の使い方）](./05_playground/README.md)**
