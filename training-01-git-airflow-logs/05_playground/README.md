# 05_playground（ハンズオン用資材一式）

このフォルダには、第1コマ〜第8コマの実践演習で使用する設定サンプル、擬似AWS・Airflowログ、調査用Pythonスクリプト、およびローカルAirflow環境が入っています。

## フォルダ構成

- `sample_configs/`：第1〜2コマのGit・コンフリクト演習で使う監視設定JSONスターター
- `sample_logs/`：第3・4・6コマで読み解く擬似AWS（CloudWatch / Lambda / EC2）およびMWAA（Airflow）イベントログ
- `scripts/`：Python標準ライブラリのみで動作する調査・シミュレーション・テストデータ生成スクリプト
  - `inspect_logs.py`：ログの件数集計・条件フィルタ・キー一覧を表示する調査ツール（第3コマ）
  - `simulate_monitor.py`：監視クエリ条件でログを判定し、検知件数と「未検知エラー」を洗い出すツール（第4・8コマ）
  - `run_local_dag_sim.py`：Dockerが使えない環境でもAirflowのDAG/Task実行・リトライ・失敗ログを体験できるシミュレータ（第5・6コマ）
  - `generate_mock_events.py`：検証試験用の擬似イベントJSONを生成するツール（第7コマ・Vol.2連携）
- `airflow/`：`docker compose up -d` で起動する軽量ローカルApache Airflow環境とサンプルDAG 2本（第5・6コマ）
- `missions/vol1_mission/`：第8コマ（Vol.1 総仕上げミニ演習）の模擬チケット2件と調査対象ログ・回答レポートテンプレート
