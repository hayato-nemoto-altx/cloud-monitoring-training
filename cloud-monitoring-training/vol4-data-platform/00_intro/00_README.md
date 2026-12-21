# Vol.4 演習の目的と進め方

Vol.1〜Vol.3の完走お疲れ様でした！
最終巻となる **Vol.4** では、これまでの「ログ監視」「メトリクス監視」「TerraformによるIaC管理」の知識を、企業の意思決定やBIレポートを支える **データ基盤（ワークフロー基盤 ＋ クラウドDWH）** へ応用します。

---

## 🎯 Vol.4 修了時のゴール

全7コマを終えると、以下の実務スキルが身につきます。

1. **Airflow（Amazon MWAA等）のジョブ階層を踏まえたバッチ監視設計**
   - ワークフロー全体（`DAG`）と個別処理（`Task`）の親子関係、一時エラーの自動リトライ（`up_for_retry`）、後続スキップ（`upstream_failed`）を区別し、誤報のない監視条件を設計できる。
2. **Snowflake の最小権限ロール設計・RSAキーペア認証・SnowSQL 操作**
   - 強い管理者権限（`ACCOUNTADMIN`）を使い回さず、監視専用の軽量ウェアハウスと最小権限ロール・RSAキーペア認証を構成できる。
   - **SnowSQL CLI** を使って手元の `.sql` ファイルを実行し、変数差し込みや実行結果の確認を素早く回せる。
3. **Datadog → Snowflake カスタムクエリによるカスタムメトリクス取得と Terraform 監視**
   - テーブルのデータ鮮度（最終更新からの経過分数）や処理エラー・滞留件数を集計するSQLを書き、Datadogのカスタムクエリ仕様（`gauge` / `count` / `tag` のカラムマッピングと実行間隔）に落とし込める。
   - 取得したカスタムメトリクスを監視する `datadog_monitor`（Terraform HCL）と、安全な本番リリース手順書（Runbook）を一気通貫で作成できる。

---

## 🛒 舞台の全体像：NovaMart データ分析基盤（DWHパイプライン）

オンラインストア **NovaMart** では、日々の注文データや在庫データを以下のパイプラインでクラウドDWH（**Snowflake**）へ集約し、経営・店舗向けのBIダッシュボードへ配信しています。

```text
[注文API / 在庫DB]
       │ (CSV出力)
       ▼
[オブジェクトストレージ (S3)]
       │
       ▼ ① Apache Airflow (DAG: novamart_daily_mart_etl) が定時実行を制御
       │    ├─ Task 1: extract_orders_s3
       │    ├─ Task 2: load_snowflake_raw
       │    └─ Task 3: build_daily_sales_mart
       ▼
[Snowflake DWH (NOVAMART_DWH)] ◀── ② SnowSQL で監視SQLを開発・検証！
  ├─ RAW スキーマ  (生データ・取り込みキュー)      ▲
  ├─ MART スキーマ (日次売上マート・在庫スナップ)  │ ③ Datadog がカスタムクエリを定期実行し
  └─ OPS スキーマ  (バッチ実行ステータス台帳)      │    データ鮮度・滞留件数をカスタムメトリクス化！
       │                                           ▼
       ▼                                    [Datadog Monitor (Terraform管理)]
[BI ダッシュボード (売上・在庫可視化)]
```

もし深夜のバッチが途中で止まったり、上流から空のファイルが届いてマートが更新されなかったりすると、翌朝スタッフが古い在庫・売上数字を見て誤った判断をしてしまいます。これを確実に捉える監視基盤を作っていきましょう！

---

## 📂 モノレポ構成での作業ディレクトリの注意

- Vol.4 のコマンドは、必ずターミナルで **`cd vol4-data-platform`** に移動した状態で実行してください。
- Gitリポジトリの管理（`.git`）は一番上の `cloud-monitoring-training/` にあるため、`vol4-data-platform/` の中では `git init` を実行しないでください。
- RSA秘密鍵ファイル（`*.p8` / `*.pem`）や `.env` は絶対にGitへコミットしないよう、`git status` とPRの `Files changed` で必ずセルフレビューを行ってください。
