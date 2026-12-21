# 【Vol.2 IaC基礎＆Datadog実践監視編】Terraform入門 × Datadogパイプライン・モニター構築

ようこそ！このフォルダ（`vol2-datadog-iac/`）は、`cloud-monitoring-training` 全4部作カリキュラムの **第2巻（Vol.2）** です（全体トップは `[../README.md](../README.md)`）。

Vol.1で身につけた「Git運用」と「誤報・検知漏れのないアラート設計」を土台に、本巻では **IaC（Terraform）の基本構文** を学んだあと、本物の **Datadog環境** にログを流し込み、ログパイプライン・CSVマスター連携（Reference Tables）・マルチアラートモニター・静観設定（Downtime）を一気通貫で構築します。

---

## 📚 全4部作ロードマップと現在地

| 巻 | フォルダ | テーマ | 利用環境 |
| :--- | :--- | :--- | :--- |
| **Vol.1** | `vol1-cloud-logs/` | Git＆クラウドログ監視基礎編 | ローカルPC・GitHub・Python 3 |
| **👉 Vol.2（本作）** | `vol2-datadog-iac/` | **IaC基礎＆Datadog実践監視編** | Terraform CLI ＋ **第3コマ後半から Datadog 14日間無料トライアル** |
| **Vol.3** | `vol3-terraform-ops/` | Terraform×Datadogチーム運用編 | GitHub × Terraform × Datadog無料トライアル後半 |
| **Vol.4** | `vol4-data-platform/` | データ基盤監視＆総合演習編 | Docker（Airflow）＋ Snowflake 30日間無料トライアル |

> [!WARNING]
> **Datadog 14日間無料トライアルは「第3コマのStep 2」まで開始しないでください！**
> 第1コマ・第2コマ（Terraform基礎）と第3コマ前半（公式無料ラボ予習）は、トライアル日数を1日も消費せずに進められます。第3コマ後半でトライアルを開始したら、14日間のうちに次巻（Vol.3）まで連続して進めるのがおすすめです。

---

## ⏱️ 演習の進め方

- **コマンドを実行する前のルール**：ターミナルで必ずこの巻のフォルダ（`cd vol2-datadog-iac`）に移動してから作業を進めてください。
- **1コマ 30〜40分程度 × 全8コマ**（合計約4.5〜5時間）で構成されています。
- 万が一、社内ネットワーク制限やトライアル期限切れでDatadogへ通信できない環境でも最後まで学習できるよう、すべてのスクリプトに **オフライン検証モード（`--dry-run` およびローカルパイプラインシミュレータ）** を同梱しています。

---

## 🗂️ 資料の目次

1. **[はじめに（Vol.2の目的・ゴール・トライアル活用のコツ）](./00_intro/00_README.md)**
2. **座学編（まずは仕組みのイメージを掴もう）**
   - [2-1. Terraform（IaC）超ざっくり入門（Resource / Variable / State / Plan）](./01_lecture/01_terraform_iac_basics.md)
   - [2-2. Datadogのログ収集とパイプライン（TagとAttribute・Grok・Reference Tables）](./01_lecture/02_datadog_logs_and_pipelines.md)
   - [2-3. 実戦的なモニターと静観設定（Multi Alert・条件分岐変数・Downtimeスコープ）](./01_lecture/03_monitors_and_downtimes.md)
3. **[環境構築編（Terraform CLIの導入：Windows WSL2 / Mac 対応）](./02_setup/01_environment.md)**
4. **実践ハンズオン編（全8コマ）**
   - [第1コマ：初めてのTerraform（ローカルファイル生成で学ぶ init / plan / apply / destroy）（約30分）](./03_hands-on/01_terraform_hello_world.md)
   - [第2コマ：変数（variable / tfvars）による環境分離と plan 差分の読み解き（約35分）](./03_hands-on/02_terraform_vars_and_plan_reading.md)
   - [第3コマ：Datadog公式無料ラボ予習と「14日間無料トライアル」安全な初期設定（約35分）](./03_hands-on/03_datadog_trial_and_api_key.md)
   - [第4コマ：HTTP APIによるログ送信と Log Pipeline（Grokパース・標準属性リマップ）（約35分）](./03_hands-on/04_send_logs_and_pipeline.md)
   - [第5コマ：Reference Tables（CSVマスター連携）による担当チーム・初動ヒント自動付与（約35分）](./03_hands-on/05_reference_table_enrichment.md)
   - [第6コマ：Multi Alert（by service,host）と条件分岐テンプレートによるLog Monitor構築（約40分）](./03_hands-on/06_log_monitors_and_multi_alert.md)
   - [第7コマ：計画メンテの静観設定（Downtimeスコープ事故防止）と Log Explorer 異常切り分け（約35分）](./03_hands-on/07_downtime_and_explorer_triage.md)
   - [第8コマ：Vol.2 総仕上げミニ演習（監視構築・Monitor JSONエクスポート・PR提出）（約40分）](./03_hands-on/08_vol2_capstone_mission.md)
5. **[Q&A・駆け込み寺（よくあるエラーと対処法）](./04_trouble/04_qa.md)**
6. **[ハンズオン資材置き場（05_playground の使い方）](./05_playground/README.md)**
