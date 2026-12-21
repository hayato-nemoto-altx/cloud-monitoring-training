# 第6コマ：Warning と Critical の閾値設計（メトリクス時系列とスパイク対策）（約35分）

ここまでは文字列の「ログ監視」を扱ってきましたが、クラウド監視のもう1つの柱がCPU使用率・メモリ使用率・ディスク使用率などの **「メトリクス（数値時系列）監視」** です。
第6コマでは、在庫管理サーバー `inventory-worker`（Amazon EC2）のCPU監視を題材に、**一瞬のスパイク（跳ね上がり）に振り回されない評価ウィンドウ設計** と **Warning / Critical の2段階閾値設計** を体験します！

---

## Step 1. 「1分間の瞬間値」で鳴らす監視ルールの問題点を見る

作業ブランチを作成し、初期のメトリクス監視ルールを `monitors/inventory_cpu_monitor.json` にコピーします。

```bash
git checkout main
git pull origin main
git checkout -b feature/tune-inventory-cpu-metric
mkdir -p monitors
cp 05_playground/sample_configs/inventory_metric_spiky.json monitors/inventory_cpu_monitor.json
```

現在の設定は `"window_minutes": 1`（直近1分間の値だけで判定）、`"warning_threshold": 70.0`、`"critical_threshold": 80.0` になっています。
25分間のCPU使用率データ（`ec2_metrics_timeseries.jsonl`）を流して挙動を見てみましょう！

```bash
python3 05_playground/scripts/evaluate_metric_rule.py   --rule monitors/inventory_cpu_monitor.json   --metrics 05_playground/sample_logs/ec2_metrics_timeseries.jsonl
```

### 実行結果の注目ポイント
出力の一番下にある `--- 📋 アラート通知イベント一覧 ---` を見てください。

```text
--- 📋 アラート通知イベント一覧 ---
  ・2026-11-05T10:04:00Z : [OK -> CRITICAL] (その時点の生値=84.5%, 1分平均=84.5%)
  ・2026-11-05T10:05:00Z : [CRITICAL -> OK] (その時点の生値=38.4%, 1分平均=38.4%)
  ・2026-11-05T10:11:00Z : [OK -> WARNING] (その時点の生値=76.5%, 1分平均=76.5%)
  ・2026-11-05T10:13:00Z : [WARNING -> CRITICAL] (その時点の生値=81.2%, 1分平均=81.2%)
  ・2026-11-05T10:21:00Z : [CRITICAL -> OK] (その時点の生値=60.0%, 1分平均=60.0%)
```

注目すべき失敗が2つあります。
1. **`10:04` の瞬間スパイク誤報**：定時ウイルススキャン等で **たった1分間だけCPUが `84.5%` に跳ね、翌分 `10:05` には `38.4%` に戻っている** のに、いきなり最高レベルの `CRITICAL` アラートが発報して1分後にすぐ復旧通知が飛んでいます。サーバーではこうした数十秒のCPUスパイクは日常茶飯事です。
2. **`Warning` と `Critical` が近すぎる**：後半（`10:10`〜）で本当に高負荷が始まった際、Warningが `70%`・Criticalが `80%` と狭いため、Warningが出てすぐCriticalに変わっており「段階分けの意味」が薄くなっています。

---

## Step 2. 「5分間平均ウィンドウ」と「75% / 90% 段階設計」へ改善する

実務のサーバーCPU監視では、以下の設計がよく使われます。
- **評価ウィンドウ（`window_minutes`）を `5` 分間平均にする**：1分だけの瞬間スパイクは5分平均でならされるため静観でき、本当に高負荷が継続したときだけ発報します。
- **Warning（`75.0%`）と Critical（`90.0%`）の役割を明確に分ける**：
  - **Warning（75%）**：「まだサービスは止まっていないが負荷が高め。チャット通知で状況確認を促す予兆レベル」
  - **Critical（90%）**：「処理詰まりやレスポンス悪化が始まる危険水準。即座にスケールアウトや原因プロセス調査を行う緊急レベル」

`monitors/inventory_cpu_monitor.json` を以下のように書き換えて保存しましょう。

```json
{
  "monitor_name": "在庫ワーカー CPU使用率監視（5分間平均・段階アラート版）",
  "service": "inventory-worker",
  "env": "prod",
  "metric_name": "cpu_usage_percent",
  "window_minutes": 5,
  "warning_threshold": 75.0,
  "critical_threshold": 90.0,
  "recovery_margin": 5.0,
  "notify_channel": "#alert-novamart-infra"
}
```

### もう一度シミュレータを実行！
```bash
python3 05_playground/scripts/evaluate_metric_rule.py   --rule monitors/inventory_cpu_monitor.json   --metrics 05_playground/sample_logs/ec2_metrics_timeseries.jsonl
```

### 改善後の結果を確認
- `10:04` に生値が `84.5%` に跳ねた瞬間も、**5分平均は `47.1%` に抑えられたため、誤報が完全にゼロ** になりました！
- 一方、`10:10` から始まった本物の高負荷では、まず **`10:14`（5分平均 77.5%）で `WARNING`（予兆通知）** が出たあと、90%超えが継続した **`10:18`（5分平均 90.2%）で `CRITICAL`（緊急通知）** へ昇格し、負荷が落ち着いた `10:23` に `OK` へ復旧しています。

> [!TIP]
> **`recovery_margin: 5.0`（ヒステリシス／復旧マージン）とは？**
> 例えば閾値 `90.0%` に対して、89.9% ➔ 90.1% ➔ 89.8% ➔ 90.2% と境界線上で値が細かく上下したとき、マージンがないと毎分「発報！」「復旧！」「発報！」と通知が連打（フラッピング）されてしまいます。「発報は90%以上、復旧は5%下がった85%未満になってから」と差をつけるのがプロのテクニックです（Datadogでも `Alert recovery threshold` として標準搭載されています）。

---

## Step 3. コミットして Pull Request でマージする

```bash
python3 -m json.tool monitors/inventory_cpu_monitor.json
git add monitors/inventory_cpu_monitor.json
git commit -m "在庫ワーカーCPU監視を5分間平均および75%/90%段階閾値に改善"
git push -u origin feature/tune-inventory-cpu-metric
```
GitHubでPRを作成・マージし、手元の `main` も `git checkout main && git pull origin main` で最新にしておきましょう。

---

## 🌟 チャレンジ課題

CPU使用率は「数分間のスパイク」がよく起きますが、**ディスク使用率（`disk_used_percent`：ログファイル等でじわじわ増え続け、100%になった瞬間に書き込み不能でシステムが即死するメトリクス）** の場合、Warning と Critical はそれぞれ何%くらいに設定し、Warningが鳴った時点でどんな対応をするのが良いか考えてみましょう！

これで第6コマは完了です！次の第7コマでは「受け取った人が迷わず動ける通知メッセージ」を設計・テストします。
