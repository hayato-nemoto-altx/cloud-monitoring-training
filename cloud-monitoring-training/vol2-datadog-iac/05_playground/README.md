# 05_playground（Vol.2 ハンズオン用資材一式）

このフォルダには、Vol.2（第1コマ〜第8コマ）で使用するTerraform基礎テンプレート、Reference Tables用マスターCSV、Datadogログ送信スクリプト、およびオフライン検証シミュレータが格納されています。

## フォルダ構成

- `.env.example`：Datadog APIキーとリージョン（`DD_SITE`）を設定する環境変数ファイルの雛形（第3コマで `.env` にコピーして使用）
- `terraform_step1/`：第1コマで使う最小構成のTerraformコード（`hashicorp/local` プロバイダー）
- `terraform_step2/`：第2コマで使う環境分離（`stg.tfvars` / `prod.tfvars`）と `plan` 差分読み解き用のTerraformコード
- `sample_data/`
  - `error_catalog.csv`：第5コマでDatadogの **Reference Tables** にアップロードするエラーコード台帳CSV
  - `legacy_shipping_samples.txt`：第4コマで **Grok Parser** のパーステスト欄に貼り付けるサンプルテキストログ
- `scripts/`（すべてPython 3標準ライブラリのみで動作・追加パッケージ不要）
  - `check_dd_connection.py`：`.env` の設定を読み込み、Datadog HTTP Logs Intake API v2 への疎通確認を行うツール（第3コマ）
  - `send_datadog_logs.py`：第4〜8コマの各シナリオの擬似ログをDatadogへリアルタイム送信（または `--dry-run` でローカル出力）するツール
  - `simulate_pipeline_offline.py`：社内プロキシ制限やトライアル期限終了後でも、手元のPCでGrokパース・CSVマスター付与・Multi Alert・Downtime静観を検証できるオフラインシミュレータ
  - `sanitize_and_validate_monitor.py`：DatadogからエクスポートしたMonitor JSON内の個人メールアドレスをマスク（匿名化）し、監視設計の品質を自動検査するツール（第8コマ）
- `missions/vol2_capstone/`：第8コマ（Vol.2 総仕上げミニ演習）の要件定義書・モニターJSON雛形・レポートテンプレート
