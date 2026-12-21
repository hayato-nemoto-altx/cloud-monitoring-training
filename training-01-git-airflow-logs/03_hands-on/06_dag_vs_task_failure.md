# 第6コマ：「DAGの失敗」と「Taskの失敗」の決定的な違いを体験する（約40分）

第6コマは、現場の監視要件定義で最もよく使う **「マルチコンポーネントDAGの失敗挙動と監視粒度」** の体験です。
1つの親DAGの中に複数の対向先連携Taskが入っているとき、1個だけ失敗すると何が起きるのかを自分の目で確かめましょう！

---

## Step 1. マルチコンポーネントDAG `delivery_system_integration` の構造を見る

Airflow画面（`http://localhost:8080`）で **`delivery_system_integration`** を開き、**`Graph`** タブを見てください。（Dockerなしの方は `05_playground/airflow/dags/delivery_system_integration.py` の末尾 `t_fetch >> [t_nexus, t_rcspush, t_offer] >> t_audit` を見てみましょう。）

```text
                       ┌─➔ [nexus_connector]          ─┐
[fetch_source_data] ───┼─➔ [rcspush_mpf_api_executor] ─┼─➔ [update_audit_log]
                       └─➔ [offer_sync_worker]        ─┘
```

1つの親DAG `delivery_system_integration` の中に、3つの対向先連携コンポーネント（`nexus` / `rcspush` / `offer`）が並列の **Task** としてぶら下がっています。実際の現場（HAKURYUUやHubbleなど）でも非常によく使われる構成です。

---

## Step 2. 特定の1タスクだけを失敗させて挙動を観察する

### 🐳 DockerでAirflowを動かしている方
1. 右上の **`▶`** ボタン横から **`Trigger DAG w/ config`**（または `▶` を押して開く設定画面）を開きます。
2. `fail_rcspush` が `true`（ON）になっていることを確認して **Trigger** を押します。
3. Graph画面をじっと観察してみてください！
   - `fetch_source_data` が **緑（success）** になります。
   - `nexus_connector` と `offer_sync_worker` も **緑（success）** になります。
   - しかし `rcspush_mpf_api_executor` は1回目のエラー後、すぐには赤（failed）にならず **黄色/オレンジ（`up_for_retry`：リトライ待機中）** になります！（15秒後に自動再試行が走ります）
   - 2回目も失敗すると、ついに `rcspush_mpf_api_executor` が **赤（`failed`）** に確定します。
   - 同時に、後続の `update_audit_log` は実行すらされず **オレンジ（`upstream_failed`：上流失敗によるスキップ）** になり、親DAG全体のステータスも **`failed`** になります。

4. 今度はもう一度 `Trigger DAG w/ config` を開き、`fail_rcspush` のスイッチを **`false`（OFF）** にしてTriggerしてみてください。今度は5つすべてのTaskが緑色になり完走します！

5. 観察が終わったら、PCのメモリを節約するためターミナルでAirflowコンテナを停止しておきましょう。
   ```bash
   cd 05_playground/airflow
   docker compose down
   cd ../..
   ```

### 💻 Dockerなし環境の方（Pythonシミュレータ）
ターミナルで以下の2パターンを実行して、出力されるJSONの `try_number`・`task_state`・`dag_state` の変化を見比べてください。

```bash
# パターン1：特定Taskがリトライの末に失敗するケース
python3 05_playground/scripts/run_local_dag_sim.py --dag delivery_system_integration --fail-task

# パターン2：一時遅延があってもリトライで回復し全Task成功するケース
python3 05_playground/scripts/run_local_dag_sim.py --dag delivery_system_integration
```

---

## Step 3. 実ログデータから「どこでアラートを鳴らすべきか」を読み解く

今観察した挙動がログとして記録された `05_playground/sample_logs/mwaa_task_events.jsonl` をVS Codeで開いて、6行のログを見比べてみましょう。

1. **2〜3行目（`nexus_connector`）に注目！**
   - `try_number: 1` で一時的な503エラーが出て `task_state: "up_for_retry"`（`status: "warn"`）になっていますが、1分後の `try_number: 2` で **`task_state: "success"` に自動回復** しています。
   - 👉 **監視設計の勘所①**：もし1回目のエラーや `warn` で即座に電話アラートを鳴らしてしまうと、「一次保守メンバーが確認したときにはもう自動リトライで直っていた」というオオカミ少年アラートが多発します。原則は **リトライ上限に達して `task_state: "failed"`（`status: "error"`）が確定したタイミング** を狙います。

2. **5〜6行目（`rcspush_mpf_api_executor` と `update_audit_log`）に注目！**
   - 5行目で `rcspush_mpf_api_executor` が `task_state: "failed"` になり、その巻き添えで6行目の `update_audit_log` が `task_state: "upstream_failed"` になっています。
   - 👉 **監視設計の勘所②**：「DAG全体が失敗したこと」だけを通知すると、運用担当者は毎回Airflowを開いて「どの連携先が落ちたんだ？」と探さなければなりません。通知タイトルに **`DAG名: {{dag_id}}` と `task名: {{task_id}}` の両方を入れる** ことで、一目で「あ、RCS Push連携が落ちたんだな」と分かるようになります。

3. **そして最大の勘所③：「新規コンポーネント追加時の改修要否判断」**
   - すでに `dag_id: delivery_system_integration` 配下の任意の `task_state: failed` を検知して `task_id` を通知するモニターが動いている場合、開発チームがこのDAGの中に4つ目の新しいTaskを追加しても、**監視モニター側のコード改修・商用リリースは一切不要でそのまま検知できます！**
   - 依頼元に「おそらく新規DAGではなく既存DAG内のTask追加だと思われるため、検証環境で検知時刻と表記だけ一緒に確認しましょう。問題なければリリース不要で監視開始できます」と返せるようになれば、もう立派な即戦力です！

---

## 🌟 チャレンジ課題

開発チームから「`update_audit_log` が `upstream_failed` になったときまで二重でアラートが飛んでくると紛らわしいので、本当に失敗した原因Task（`rcspush_mpf_api_executor`）の1通だけ鳴るようにしたい」と相談されたら、ログのどのキーと値を監視クエリ条件に指定すればよいでしょうか？
`05_playground/sample_logs/mwaa_task_events.jsonl` の5行目と6行目を見比べて、答え（条件式）を1行考えてみましょう！（ヒント：`task_state` の値に注目！）

これで第6コマは完了です！残すところあと2コマです。
