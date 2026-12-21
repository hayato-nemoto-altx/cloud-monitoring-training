# 第4コマ：誰かが画面を直接いじった！？「ドリフト」の検知と2つの整合パターン（約35分）

Terraformで綺麗に監視をコード化した現場でも、必ず起きるのが **ドリフト（Configuration Drift：Web画面での手動変更によるコードとの乖離）** です。
第4コマでは、自分の手でDatadog画面（またはオフライン擬似クラウド）にドリフトを発生させ、**「処方箋A：うっかり変更をコード正で巻き戻す」** と **「処方箋B：妥当な緊急チューニングをコード側へ正式採用して `No changes.` に収束させる」** の両方を体験します！

---

## Step 1. Web画面での手動変更（ドリフト）を発生させて検知する

まずは作業ブランチを作成します。
```bash
git checkout main
git pull origin main
git checkout -b feature/vol3-reconcile-drift
```

### 🌐 Datadog トライアル接続中の方：実際にブラウザ画面からモニターをいじってみよう！
Datadogの `Monitors ➔ Manage Monitors` を開き、`[stg]` 側の2つのモニターを **わざとブラウザの `Edit` ボタンで直接書き換えて保存** してみてください！
1. **`[NovaMart][stg] ... 確定エラー監視 [IaC]`**：
   - 誰かが負荷試験中に一時的に緩めて戻し忘れた想定で、Alert threshold を `5` ➔ **`20`** に変え、タイトル末尾に `(一時テスト中あとで戻す)` と書き足して `Save` します。
2. **`[NovaMart][stg] payment-service 外部決済応答遅延監視 [IaC]`**：
   - 昨夜の当番が決済チームと合意のうえ誤報対策で緊急調整した想定で、Alert threshold を `3` ➔ **`4`**、Warning threshold を `1` ➔ **`2`** に変えて `Save` します。

保存したら、手元のコードを1文字も触っていない状態で `terraform plan` を打ってみましょう！
```bash
source 05_playground/scripts/load_dd_env.sh
cd terraform_ops
terraform plan -state="states/stg.tfstate" -var-file="envs/stg.tfvars"
cd ..
```

### 💻 オフライン環境の方：ドリフト発生済みの擬似クラウド状態で検知しよう！
同梱の `drifted_stg_state.json` を作業用にコピーしてシミュレータを実行すると、まったく同じ2件のドリフトが検出されます！
```bash
mkdir -p tmp_out
cp 05_playground/mock_remote_state/drifted_stg_state.json tmp_out/drifted_stg.json

python3 05_playground/scripts/simulate_drift_and_plan.py   --dir terraform_ops   --var-file terraform_ops/envs/stg.tfvars   --remote-state tmp_out/drifted_stg.json
```

### 🔍 検知結果を読む！
手元の `.tf` ファイルは一切変えていないのに、**`Plan: 0 to add, 2 to change, 0 to destroy.`** と出てきました！
- `novamart_error_monitor`：画面上の `20` をコードの `5` に戻そうとしている（`20 -> 5`）
- `payment_latency_monitor`：画面上の `4`（warning `2`）をコードの `3`（warning `1`）に戻そうとしている（`4 -> 3`）

ここで何も調べずに思考停止で `apply` してしまうと、2つ目の「決済チームと合意した正当な夜間緊急チューニング（`4`）」まで元の `3` に先祖返りして再び誤報が鳴り出してしまいます！

---

## Step 2. 処方箋B（コード側への取り込み）と処方箋A（コード正での上書き復旧）を使い分ける

チームにヒアリングした結果、以下の方針が決まりました。
- **1つ目（`novamart_error_monitor` の `20`）**：ただの戻し忘れミス ➔ **処方箋A（コードの `5` が正しいので、実環境を上書きして戻す）**
- **2つ目（`payment_latency_monitor` の `critical=4, warning=2`）**：今後も正式採用したい値 ➔ **処方箋B（`monitors.tf` のコードを `4` と `2` に書き換えて実環境と一致させる）**

### ① まず処方箋Bとして `terraform_ops/monitors.tf` を更新する
VS Codeで `terraform_ops/monitors.tf` を開き、後半にある `payment_latency_monitor` の **2箇所**（`query` 末尾の `>= 3` と `monitor_thresholds` の `critical = 3` / `warning = 1`）を **`4` と `2`** に書き換えて保存します。

```hcl
  query = "logs(\"source:novamart-app env:${var.env} service:payment-service @latency_ms:>3000\").index(\"*\").rollup(\"count\").by(\"host\").last(\"5m\") >= 4"
...
  monitor_thresholds {
    critical = 4
    warning  = 2
  }
```
（※クエリ末尾の `>= 4` と `critical = 4` の両方を揃えるのが座学①で学んだ鉄則でしたね！）

### ② もう一度 `plan` を見て、`payment_latency_monitor` の差分が消えたことを確認する！
```bash
python3 05_playground/scripts/inspect_hcl_and_security.py --dir terraform_ops

# --- トライアル接続中の方 ---
cd terraform_ops
terraform plan -state="states/stg.tfstate" -var-file="envs/stg.tfvars"

# --- オフライン環境の方（別コマンド） ---
# python3 05_playground/scripts/simulate_drift_and_plan.py --dir terraform_ops --var-file terraform_ops/envs/stg.tfvars --remote-state tmp_out/drifted_stg.json
```

見てください！`payment_latency_monitor` は実環境とコードが完全に一致したため差分リストから消え、**戻し忘れミスだった `novamart_error_monitor` だけの `Plan: 0 to add, 1 to change, 0 to destroy.` に絞られました！**

### ③ `apply` で処方箋Aを適用し、最終的に `No changes.` に到達させる！
```bash
# --- トライアル接続中の方（terraform_ops 内） ---
terraform apply -state="states/stg.tfstate" -var-file="envs/stg.tfvars"
terraform plan -state="states/stg.tfstate" -var-file="envs/stg.tfvars"
# ↑ 緑文字で "No changes. Your infrastructure matches the configuration." と出れば完全一致！
cd ..

# --- オフライン環境の方 ---
# python3 05_playground/scripts/simulate_drift_and_plan.py --dir terraform_ops --var-file terraform_ops/envs/stg.tfvars --remote-state tmp_out/drifted_stg.json --apply
# python3 05_playground/scripts/simulate_drift_and_plan.py --dir terraform_ops --var-file terraform_ops/envs/stg.tfvars --remote-state tmp_out/drifted_stg.json
```

---

## Step 3. 本番環境にも変更を適用して PR マージする

`payment_latency_monitor` の閾値改善は本番にも反映するため、（接続中の方は `prod.tfstate` / `prod.tfvars` にも `apply` したうえで）コミットしてPRマージしましょう！

```bash
git add terraform_ops/monitors.tf
git commit -m "Vol.3 第4コマ：決済遅延監視の緊急閾値調整(4件)をコードへ取り込みドリフト解消"
git push -u origin feature/vol3-reconcile-drift
```
GitHubでPRを作成・マージし、`git checkout main && git pull origin main` で最新化しておきます。

---

## 🌟 チャレンジ課題

Datadog画面上で「そもそもこのモニターはTerraform管理中だから、緊急時以外は画面から直接いじらないでね！」と他のチームメンバーに気づいてもらうには、どんな工夫が有効でしょうか？（ヒント：私たちがモニター名の末尾に付けた **`[IaC]`** という目印や、`message` の末尾に `※このモニターはGitHubリポジトリでTerraform管理されています` と1行書いておく工夫が現場でよく使われます！）

これで前半4コマが終了です！後半の第5コマでは、HCL特有のコンフリクト解消に挑みます。
