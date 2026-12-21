# 【Vol.3 Terraform×Datadogチーム運用編】監視のコード化（IaC）・ドリフト検知・HCLコンフリクト解消

ようこそ！このフォルダ（`vol3-terraform-ops/`）は、`cloud-monitoring-training` 全4部作カリキュラムの **第3巻（Vol.3）** です（全体トップは `[../README.md](../README.md)`）。

Vol.2ではDatadogのWeb画面（GUI）でログパイプラインとMulti Alertモニターを手作りし、その完成形をJSONとしてエクスポートしました。本巻ではそれを **Terraform（`DataDog/datadog` Provider v4）で完全にコード化（IaC）** し、実務のチーム運用で必ず直面する **「検証（`stg`）先行デプロイ」「GUI手動変更によるドリフトの検知・整合」「`.tf` コンフリクト解消とファイル分割」「Provider更新と異常時の切り戻し」** をすべて体験します。

---

## 📚 全4部作ロードマップと現在地

| 巻 | フォルダ | テーマ | 利用環境 |
| :--- | :--- | :--- | :--- |
| **Vol.1** | `vol1-cloud-logs/` | Git＆クラウドログ監視基礎編 | ローカルPC・GitHub・Python 3 |
| **Vol.2** | `vol2-datadog-iac/` | IaC基礎＆Datadog実践監視編 | Terraform CLI ＋ Datadog 14日間無料トライアル前半 |
| **👉 Vol.3（本作）** | `vol3-terraform-ops/` | **Terraform×Datadogチーム運用編** | GitHub × Terraform CLI × **Datadog 14日間無料トライアル後半** |
| **Vol.4** | `vol4-data-platform/` | データ基盤監視＆総合演習編 | Docker（Airflow）＋ Snowflake 30日間無料トライアル |

> [!TIP]
> **もし Datadog 14日間無料トライアルの期限が切れてしまっていても大丈夫！**
> 社内ネットワーク制限やトライアル期限終了後でも全8コマを完走できるよう、HCL構文・セキュリティ静的検査ツール（`inspect_hcl_and_security.py`）と、ローカルの `.tf` コードと擬似クラウド状態を比較して `terraform plan` やGUIドリフトを再現するシミュレータ（`simulate_drift_and_plan.py`）を同梱しています。

---

## ⏱️ 演習の進め方

- **コマンドを実行する前のルール**：ターミナルで必ずこの巻のフォルダ（`cd vol3-terraform-ops`）に移動してから作業を進めてください。
- **1コマ 35〜40分程度 × 全8コマ**（合計約4.75時間）で構成されています。
- APIキーとApplicationキーは **コードや `.tfvars` に一切書かず、環境変数（`DD_API_KEY` / `DD_APP_KEY` / `DD_HOST`）で渡す** 実務標準のセキュア運用を徹底します。

---

## 🗂️ 資料の目次

1. **[はじめに（Vol.3の目的・ゴール・作業ルール）](./00_intro/00_README.md)**
2. **座学編（まずはチームIaC運用の勘所を掴もう）**
   - [2-1. Datadog Terraform Provider v4 の仕組みと認証・エスケープの罠](./01_lecture/01_datadog_provider_and_auth.md)
   - [2-2. PRベースの変更フロー（stg先行反映）と「ドリフト（手動変更）」への処方箋](./01_lecture/02_pr_deploy_and_drift.md)
   - [2-3. コンフリクトを防ぐファイル分割・Provider更新・異常時の切り戻し原則](./01_lecture/03_file_split_and_upgrade_safety.md)
3. **[環境構築編（Application Keyの発行と環境変数ローダーの設定）](./02_setup/01_environment.md)**
4. **実践ハンズオン編（全8コマ）**
   - [第1コマ：Provider v4 認証と初めての `datadog_monitor` コード化デプロイ（約35分）](./03_hands-on/01_provider_auth_and_first_monitor.md)
   - [第2コマ：`datadog_logs_custom_pipeline` のコード化と Grok `%` エスケープの罠（約35分）](./03_hands-on/02_pipeline_as_code_and_escape.md)
   - [第3コマ：検証（`stg`）先行反映から本番（`prod`）適用・`main` マージまでのPR運用（約35分）](./03_hands-on/03_stg_to_prod_pr_workflow.md)
   - [第4コマ：誰かが画面を直接いじった！？「ドリフト」の検知と2つの整合パターン（約35分）](./03_hands-on/04_detect_and_reconcile_drift.md)
   - [第5コマ：1人2役で `.tf` コンフリクトを解消せよ！閉じカッコずれと `fmt / validate`（約35分）](./03_hands-on/05_hcl_conflict_resolution.md)
   - [第6コマ：巨大 `.tf` からの卒業！サービス別ファイル分割と `for_each` 量産設計（約35分）](./03_hands-on/06_split_files_and_for_each.md)
   - [第7コマ：Providerメジャー更新（v3→v4廃止属性の修正）と異常時の切り戻し判断（約35分）](./03_hands-on/07_provider_upgrade_and_rollback.md)
   - [第8コマ：Vol.3 総仕上げミニ演習（監視コード拡張・ドリフト監査・静的検査・PR提出）（約40分）](./03_hands-on/08_vol3_capstone_mission.md)
5. **[Q&A・駆け込み寺（よくあるエラーと対処法）](./04_trouble/04_qa.md)**
6. **[ハンズオン資材置き場（05_playground の使い方）](./05_playground/README.md)**
