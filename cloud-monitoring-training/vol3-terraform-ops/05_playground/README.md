# 05_playground（Vol.3 ハンズオン用資材一式）

このフォルダには、Vol.3（第1コマ〜第8コマ）で使用する Terraform × Datadog スターターコード、環境変数ローダー、HCL静的セキュリティ検査スクリプト、およびオフラインでもドリフト検知を体験できるPlanシミュレータが入っています。

## フォルダ構成

- `.env.example`：`DD_API_KEY`・`DD_APP_KEY`・`DD_SITE` を設定する環境変数ファイルの雛形（`vol3-terraform-ops/.env` にコピーして使用）
- `terraform_starter/`：第1〜5コマの土台となる Terraform（`DataDog/datadog` v4系）構成一式
  - `versions.tf` / `providers.tf` / `variables.tf` / `monitors.tf` / `outputs.tf`
  - `rules/shipping_grok.txt`：第2コマで `file()` 読み込みするGrokパースルール（`%{...}` 衝突回避用）
  - `envs/stg.tfvars`・`envs/prod.tfvars`：検証・本番の環境別パラメータ
- `legacy_v3_sample/`：第7コマ（Provider v3→v4 アップグレード演習）で修正する旧記法サンプル
- `mock_remote_state/`：オフライン環境やトライアル期限終了後でも第4コマのGUIドリフト検知を体験できる擬似クラウド状態データ
- `scripts/`（Python 3 標準ライブラリのみ・追加パッケージ不要）
  - `load_dd_env.sh`：`source` で読み込み、`.env` から `DD_API_KEY` / `DD_APP_KEY` / `DD_HOST` を環境変数へ安全にセットするスクリプト
  - `check_dd_terraform_auth.py`：API Key と Application Key の両方の認証・モニター操作権限を事前診断するツール
  - `inspect_hcl_and_security.py`：`.tf` / `.tfvars` のシークレット直書き、コンフリクト記号残り、v4廃止属性（`locked` 等）、Grok未エスケープ `%{`、クエリ閾値不一致を自動検査するリンター
  - `simulate_drift_and_plan.py`：オフライン環境向けに `.tf` コードと擬似クラウド状態JSONを比較し、`terraform plan` 差分やGUI手動変更（ドリフト）を再現するシミュレータ
- `missions/vol3_capstone/`：第8コマ（Vol.3 総仕上げミニ演習）の要件定義書・本番ドリフト監査スナップショット・レポート雛形
