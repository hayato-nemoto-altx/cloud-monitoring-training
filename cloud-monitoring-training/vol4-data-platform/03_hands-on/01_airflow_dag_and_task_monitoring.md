# 第1コマ：ローカルAirflowで体験する「DAG失敗」と「Task失敗・リトライ」の監視設計（約35分）

お疲れ様です！いよいよ最終巻 Vol.4 のスタートです。
第1コマでは、まだSnowflakeの無料トライアル日数を消費せず、手元のPC（Docker または Pythonシミュレータ）で **Apache Airflow** を動かし、バッチ監視で一番大切な **「DAGとTaskの階層」「自動リトライ中の一時エラー除外」「原因Taskの特定」** を体験します。

---

## Step 1. 作業ブランチを切り、ローカルAirflowを起動する

まずはターミナルで `vol4-data-platform` フォルダへ移動し、作業ブランチを作成します。

```bash
cd vol4-data-platform

git checkout main
git pull origin main
git checkout -b feature/vol4-airflow-monitoring
```

### 🐳 Docker が使える環境の方
`05_playground/airflow` へ移動してコンテナを起動します。

```bash
cd 05_playground/airflow
docker compose up -d
```
（※初回のみイメージ取得に2〜3分かかります。起動後30〜60秒待ってから以下のコマンドでログイン用 `admin` パスワードを確認します。）

```bash
docker logs novamart-local-airflow 2>&1 | grep "Password for user 'admin'"
```
ブラウザで **`http://localhost:8080`** を開き、`admin` と表示されたパスワードでログインしてください。一覧に **`novamart_daily_mart_etl`** が表示されていれば起動成功です！（ターミナルは `cd ../..` で `vol4-data-platform` 直下に戻しておきます。）

### 💻 Docker が使えない環境の方（Pythonシミュレータ）
Dockerなしで同じDAG構成とログ遷移を体験できるスクリプトを用意しています。Step 2・Step 3 では以下の2コマンドを実行して出力されるJSONログを比較してください。

```bash
# パターンA：全Taskが正常完走（一時リトライ回復を含む）するケース
python3 05_playground/scripts/run_airflow_sim.py --mode success_after_retry

# パターンB：特定Taskがリトライ上限に達して失敗し、後続がスキップされるケース
python3 05_playground/scripts/run_airflow_sim.py --mode task_failed
```

---

## Step 2. DAG の親子構造（Graph）と「自動リトライ回復」を観察する

Airflowの画面で **`novamart_daily_mart_etl`** をクリックし、**`Graph`** タブを開いて構造を確認しましょう（シミュレータの方は `05_playground/airflow/dags/novamart_daily_mart_etl.py` をVS Codeで開いて末尾の `>>` の繋がりを見てみましょう）。

```text
                        ┌─➔ [load_orders_snowflake_raw]    ─┐
[extract_orders_s3] ────┤                                   ├─➔ [build_daily_sales_mart]
                        └─➔ [load_inventory_snowflake_raw] ─┘
```

1つの親DAG `novamart_daily_mart_etl` の中に、4つの **Task** がぶら下がっています。

1. 右上の **`▶`（Trigger DAG w/ config）** を開き、パラメータ `fail_inventory_load` を **`false`** にして実行（Trigger）します。
2. `load_orders_snowflake_raw` は1回目の試行で一時的な通信遅延を起こして黄色（`up_for_retry`）になりますが、数秒後のリトライ2回目で自動回復して緑色（`success`）に変わり、後続の `build_daily_sales_mart` まで完走します。
   - 👉 **監視の勘所①**：もし `up_for_retry`（リトライ待機中）の段階で緊急アラートを鳴らしてしまうと、担当者が画面を開いたときにはすでに緑色（正常完走）になっており、Vol.1で学んだ「オオカミ少年アラート」になってしまいます。

---

## Step 3. 特定Taskの確定失敗（`failed`）と後続スキップ（`upstream_failed`）を観察する

1. 今度は `Trigger DAG w/ config` で `fail_inventory_load` を **`true`** にして実行してみます。
2. 画面の色変化（またはシミュレータの出力JSON）に注目してください！
   - `load_inventory_snowflake_raw` がリトライ上限に達した瞬間、赤色の **`failed`** に確定します。
   - その直後、合流先である `build_daily_sales_mart` は1回も実行されないままオレンジ色の **`upstream_failed`（上流失敗によるスキップ）** となり、DAG全体のステータスも `failed` になります。
   - 👉 **監視の勘所②**：ログ監視クエリを組むときは、`task_state:up_for_retry` と `task_state:upstream_failed` を除外し、**実際に落ちた原因そのものである `task_state:failed` だけを検知して通知タイトルに `{{dag_id}}` と `{{task_id}}` の両方を載せる** ことで、「どのDAGの、どの処理で止まったか」が1通のアラートで即座に特定できます。

3. 観察が終わったら、PCのメモリ節約のためAirflowコンテナを停止しておきましょう。
   ```bash
   cd 05_playground/airflow
   docker compose down
   cd ../..
   ```

---

## Step 4. バッチ監視ルール定義を作成してセルフレビュー＆マージする

学んだ条件を `monitors/airflow_mart_etl_monitor.json` として記録・保存しましょう。

```bash
mkdir -p monitors
cat << 'EOF' > monitors/airflow_mart_etl_monitor.json
{
  "monitor_name": "[CRITICAL][prod] Airflow バッチ確定失敗監視 ({{dag_id}} / {{task_id}})",
  "source": "airflow.task",
  "env": "prod",
  "target_task_state": "failed",
  "exclude_task_states": ["up_for_retry", "upstream_failed"],
  "title_template": "[CRITICAL][{{env}}] Airflow Task失敗: DAG={{dag_id}} / Task={{task_id}}",
  "body_template": "発生時刻: {{timestamp}}
最終試行回数: {{try_number}}
詳細: {{message}}

【初動対応ステップ】
1. Airflow画面で該当Taskのログ末尾スタックトレースを確認
2. 連携先DWH(Snowflake)への再ロードと後続TaskのClear(再実行)要否を判断"
}
EOF

python3 -m json.tool monitors/airflow_mart_etl_monitor.json
```

構文チェックが通ったらコミット＆プッシュし、GitHub上で Pull Request を作成して `Files changed` をセルフレビューしたうえで、自分で `main` へマージします。

```bash
git status
git add monitors/airflow_mart_etl_monitor.json
git commit -m "Vol.4 第1コマ：Airflow確定失敗(task_state:failed)の監視定義を追加"
git push -u origin feature/vol4-airflow-monitoring
```
（※GitHubでPRマージ後、`git checkout main && git pull origin main` で最新化しておきます。）

---

## 🌟 チャレンジ課題

もし `novamart_daily_mart_etl` が「毎日深夜 02:00 に起動するスケジュール」だったとして、**Airflowのスケジューラ自体がフリーズしてしまい、02:00 になってもDAGが起動すらされなかった（失敗ログすら1行も出ない！）** 場合、この失敗ログ監視だけでは気づけません。次の第2〜5コマで作る「Snowflake側のデータ鮮度（最終更新からの経過分数）監視」がなぜ最後の砦として不可欠なのか、イメージを膨らませながら第2コマへ進みましょう！
