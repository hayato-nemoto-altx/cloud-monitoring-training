# 05_playground（ハンズオン用資材一式）

このフォルダには、第1コマ〜第8コマの実践演習で使用する設定サンプル、架空ECサイト「NovaMart」の擬似クラウドログ・メトリクス、およびPython標準機能のみで動作する検証スクリプトが入っています。

## フォルダ構成

- `sample_configs/`：各コマのスタート地点となる設定・監視ルールJSONファイル
- `sample_logs/`：CloudWatch / Lambda / EC2 / アプリケーションの擬似ログ（`.json` / `.jsonl`）および時系列メトリクス
- `scripts/`：Python 3 標準ライブラリのみで動作する調査・シミュレーションツール
  - `inspect_logs.py`：ログの件数集計・条件フィルタ・キー一覧を表示する調査ツール（第3コマ）
  - `evaluate_log_monitor.py`：ログ監視ルールJSONを評価し、正検知・誤報（ノイズ）・検知漏れを判定するシミュレータ（第4・5・8コマ）
  - `evaluate_metric_rule.py`：時系列メトリクスに対して評価ウィンドウ（N分間平均）とWarning/Critical閾値を検証するツール（第6コマ）
  - `generate_test_events.py`：監視テスト用の擬似イベントJSONを生成するツール（第7コマ）
  - `render_alert_preview.py`：監視ルールの通知テンプレートにイベントを流し込み、実際のチャット通知文面と未展開変数を検査するツール（第7・8コマ）
- `missions/vol1_capstone/`：第8コマ（Vol.1 総仕上げミニ演習）の要件書・検証用ログ・レポート雛形
