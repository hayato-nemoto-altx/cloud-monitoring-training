# 第5コマ：DockerでローカルAirflowを起動し、DAGを動かしてみよう（約35分）

後半戦へようこそ！第5・6コマでは、AWSのデータ基盤でバッチ処理の司令塔として動いている **Amazon MWAA（中身は Apache Airflow）** を自分のパソコン上で動かします。
百聞は一見に如かず。画面でDAGとTaskが動く様子を見るだけで、現場チケットの会話が一気にイメージできるようになります！

> [!TIP]
> **会社のPC制限等で Docker が使えない方へ**
> Dockerが動かせない環境でも大丈夫なように、後半の「代替ルート（Pythonシミュレータ）」を用意しています。Dockerが使える方はStep 1から、使えない方はStep 1を飛ばして **「💡 Dockerが使えない環境の場合」** へ進んでください。

---

## Step 1. Docker でローカル Airflow を立ち上げる

1. ターミナルで `05_playground/airflow` フォルダへ移動し、コンテナを起動します。
   ```bash
   cd 05_playground/airflow
   docker compose up -d
   ```
   （※初回のみAirflowの公式イメージをダウンロードするため2〜3分ほどかかります。2回目以降は数秒で立ち上がります！）

2. 起動完了とログイン用パスワードを確認します。
   立ち上がってから30〜60秒ほど待って、以下のコマンドで起動ログから自動生成された `admin` パスワードを確認します。
   ```bash
   docker logs training-local-airflow 2>&1 | grep "Password for user 'admin'"
   ```
   `Password for user 'admin': xxxxxxxxxxxxxxxx` と表示された文字列をコピーします。
   （※もし何も出ない場合は、もう20秒ほど待ってからもう一度実行するか、`docker exec training-local-airflow cat /opt/airflow/standalone_admin_password.txt` を実行するとパスワードが表示されます。）

3. ブラウザ（Chrome等）を開き、**`http://localhost:8080`** にアクセスします。
   - **Username**：`admin`
   - **Password**：先ほどコピーしたパスワード
   を入力して Sign In すると、Airflowの管理画面が開きます！

---

## Step 2. サンプルDAG① `daily_sales_pipeline` の構造を観察する

一覧画面に、今回の演習用に仕込んだ2つのDAGが表示されています。まずは **`daily_sales_pipeline`** をクリックし、上部タブの **`Graph`** を開いてみてください。

```text
[extract_csv_from_s3] ➔ [validate_csv_schema] ➔ [load_to_snowflake] ➔ [notify_completion]
```

- この画面全体（1本のパイプライン全体）が **1つの DAG（`dag_id: daily_sales_pipeline`）** です。
- 四角い箱1つひとつが **Task（`task_id`）** です。
- VS Codeで `05_playground/airflow/dags/daily_sales_pipeline.py` を開いて一番下の行を見てみましょう。
  ```python
  t1_extract >> t2_validate >> t3_load >> t4_notify
  ```
  Pythonコードの `>>` が、そのまま画面上の矢印（実行順序）になっていることが分かります！

---

## Step 3. DAGを手動実行（Trigger）してログを確認する

1. 画面右上の再生ボタン **`▶`（Trigger DAG）** をクリックします。
2. 数秒ごとに四角い箱の枠線が「薄緑（running）」➔「濃い緑（success）」へと順番に変わっていき、最終的に4つすべてのTaskが濃い緑色になれば完走成功です！
3. `load_to_snowflake` の四角い箱をクリックし、右側に出たパネルの **`Logs`** タブを開いてみましょう。
   ログの中に、以下のようなJSON行が出力されているはずです。
   ```json
   {"source": "amazon_mwaa", "account_tag": "hubble", "env": "stg", "dag_id": "daily_sales_pipeline", "task_id": "load_to_snowflake", "status": "info", "message": "Snowflake MART.DAILY_SALES へのロード完了"}
   ```
   本番のAmazon MWAAでも、まさにこの各Taskの実行ログやメトリクスがCloudWatch経由でDatadogへ送られてきています。

4. リポジトリの一番上のフォルダへ戻っておきます（Airflowは次の第6コマでも使うので、まだ起動したままでOKです）。
   ```bash
   cd ../..
   ```

---

## 💡 Dockerが使えない環境の場合（Pythonシミュレータでの体験）

Dockerが利用できないPCでは、リポジトリの一番上のフォルダで以下を実行してください。

```bash
python3 05_playground/scripts/run_local_dag_sim.py --dag daily_sales_pipeline
```

`05_playground/airflow/dags/daily_sales_pipeline.py` をVS Codeで開き、コードに書かれた4つの `task_id` が順番に `task_state: "success"` となり、最後の4つ目が終わった瞬間に初めて `dag_state: "success"` に変わる様子を出力JSONで確認しましょう！

---

## 🌟 チャレンジ課題

`05_playground/airflow/dags/daily_sales_pipeline.py` の中に、5つ目のTask **`t5_refresh_bi_cache`（メッセージ：`"Tableauキャッシュ更新リクエスト送信"`）** を追加し、`t4_notify >> t5_refresh_bi_cache` で繋いで保存してみましょう。
30秒ほど待ってAirflowのブラウザ画面をリロード（更新）すると、自動的に5つ目の箱が増えています！もう一度 `▶` で動かして5つ目まで緑色になるのを確かめてみてください。（確認後はコミットしても、元に戻してもOKです。）

これで第5コマは完了です！次の第6コマでは、いよいよ「一部のTaskだけが失敗したとき」のリアルな挙動を観察します。
