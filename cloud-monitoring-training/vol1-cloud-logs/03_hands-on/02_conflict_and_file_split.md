# 第2コマ：1人2役で「コンフリクト」を味わい、ファイル分割で防ぐ（約35分）

チームで設定ファイルを共同管理していると、必ず出会うのが **コンフリクト（競合）** です。
実務の急ぎの場面で初めて遭遇すると慌ててしまうため、このコマでは1人2役（AさんとBさん）を演じて **「わざとコンフリクトを起こして綺麗に直す技術」** と **「そもそもコンフリクトを起こさないファイル分割の設計」** を両方体験します！

---

## 前半戦：コンフリクトをわざと起こして手で直す

### Step 1. 共通の閾値ファイルを `main` に準備する
まず最新化した `main` ブランチに、共通リソース監視の設定ファイル `configs/common_thresholds.json` を追加してプッシュします。

```bash
git checkout main
git pull origin main
cp 05_playground/sample_configs/common_thresholds.json configs/common_thresholds.json
git add configs/common_thresholds.json
git commit -m "共通リソース監視の初期設定を追加"
git push origin main
```

### Step 2. 【Aさんの作業】Critical閾値を `80%` に変更して先にマージする
1. `main` からブランチ `feature/threshold-team-a` を切ります。
   ```bash
   git checkout -b feature/threshold-team-a
   ```
2. `configs/common_thresholds.json` を開き、`"cpu_critical_percent": 85,` を **`80`** に、`"notify_channel"` を **`"#alert-novamart-sre"`** に変更して保存します。
   ```json
   {
     "rule_name": "NovaMart 共通サーバーリソース監視",
     "target_env": "prod",
     "cpu_warning_percent": 75,
     "cpu_critical_percent": 80,
     "notify_channel": "#alert-novamart-sre"
   }
   ```
3. コミット＆プッシュし、GitHubでPRを作成して **そのまま `main` へマージ** します。
   ```bash
   git add configs/common_thresholds.json
   git commit -m "Aさん：CPU危険閾値を80%に引き下げ"
   git push -u origin feature/threshold-team-a
   ```
   （※ブラウザでPR作成 ➔ `Merge pull request` まで完了させてください！）

### Step 3. 【Bさんの作業】古い `main` から同じ行を編集する
次は、Aさんが変更をマージしたことをまだ知らない「Bさん」を演じます。

1. 手元で `main` ブランチに戻ります。
   ```bash
   git checkout main
   ```
   > [!WARNING]
   > **超重要：ここでは絶対に `git pull` をしないでください！**
   > あえて古い `main`（`cpu_critical_percent` が `85` のままの状態）からブランチを切ることで、複数人の同時編集を再現します。（うっかりPullしてしまった場合は `[04_trouble/04_qa.md](../04_trouble/04_qa.md)` のQ2の手順で戻せます。）

2. 古い `main` からブランチ `feature/threshold-team-b` を切ります。
   ```bash
   git checkout -b feature/threshold-team-b
   ```
3. `configs/common_thresholds.json` の同じ箇所を **`90`** と **`"#alert-novamart-app"`** に書き換えて保存します。
   ```json
   {
     "rule_name": "NovaMart 共通サーバーリソース監視",
     "target_env": "prod",
     "cpu_warning_percent": 75,
     "cpu_critical_percent": 90,
     "notify_channel": "#alert-novamart-app"
   }
   ```
4. コミット＆プッシュして、GitHubでPR作成画面を開きます。
   ```bash
   git add configs/common_thresholds.json
   git commit -m "Bさん：CPU危険閾値を90%に変更"
   git push -u origin feature/threshold-team-b
   ```

**【結果】** GitHub画面に **`Can't automatically merge`（コンフリクト発生）** と表示され、マージボタンが押せなくなりました！AさんとBさんが同じ行を別々の値に書き換えたため、Gitが安全のために止めてくれた状態です。

---

### Step 4. 手元のVS Codeでコンフリクトを安全に解消する

コンフリクトが起きたときは、手元のPCに最新の `main` を取り込んでエディタで直し、構文チェックを通してから再プッシュするのが安全な手順です。

1. 手元の `main` を最新状態に更新（Pull）します。
   ```bash
   git checkout main
   git pull origin main
   ```
2. Bさんのブランチに戻り、最新の `main` をマージします。
   ```bash
   git checkout feature/threshold-team-b
   git merge main
   ```
   （SourceTreeの場合は、`feature/threshold-team-b` を開いた状態で左側の `main` を右クリック ➔「現在のブランチに `main` をマージ」を選びます。）

3. VS Codeで `configs/common_thresholds.json` を開くと、衝突マーカーが入っています。
   ```text
   <<<<<<< HEAD
     "cpu_critical_percent": 90,
     "notify_channel": "#alert-novamart-app"
   =======
     "cpu_critical_percent": 80,
     "notify_channel": "#alert-novamart-sre"
   >>>>>>> main
   ```
4. AさんとBさんで相談し「早期検知のため閾値は `80` を採用し、通知先は `#alert-novamart-sre` に統一する」と決まった想定で、**`<<<<<<<`、`=======`、`>>>>>>>` の記号行をすべて消して** 綺麗なJSONに整えて保存します。
   ```json
   {
     "rule_name": "NovaMart 共通サーバーリソース監視",
     "target_env": "prod",
     "cpu_warning_percent": 75,
     "cpu_critical_percent": 80,
     "notify_channel": "#alert-novamart-sre"
   }
   ```
5. **必ず構文チェックを通してから** コミット＆プッシュします。
   ```bash
   python3 -m json.tool configs/common_thresholds.json
   git add configs/common_thresholds.json
   git commit -m "mainとのコンフリクトを解消"
   git push origin feature/threshold-team-b
   ```
6. GitHubのPR画面に戻ると **`Merge pull request`** が押せるようになっています！マージを完了し、手元の `main` も `git checkout main && git pull origin main` で最新にしておきましょう。

---

## 後半戦：サービスごとにファイルを分けてコンフリクトを防ぐ

巨大な1つのファイルに全サービスの設定を書いていると、毎回コンフリクトが起きてしまいます。**「サービスごとに設定ファイルを分ける（関心の分離）」** だけで、チーム開発は劇的に平和になります。

1. 最新化した `main` からブランチ `feature/add-order-rule` を切り、`configs/order_api_rule.json` を新規作成してPRマージします。
   ```bash
   git checkout -b feature/add-order-rule
   cat << 'EOF' > configs/order_api_rule.json
   {
     "service": "order-api",
     "latency_critical_ms": 3000
   }
   EOF
   git add configs/order_api_rule.json
   git commit -m "order-api用の個別監視設定を追加"
   git push -u origin feature/add-order-rule
   ```
   （※GitHubでPRを作成してマージします）

2. わざと手元の `main` をPullしない古い状態のまま、別ブランチ `feature/add-inventory-rule` を切って別ファイル `configs/inventory_rule.json` を作り、PR画面を開きます。
   ```bash
   git checkout main
   # ⚠️ あえて git pull せずに古い状態からブランチを切る！
   git checkout -b feature/add-inventory-rule
   cat << 'EOF' > configs/inventory_rule.json
   {
     "service": "inventory-worker",
     "disk_critical_percent": 85
   }
   EOF
   git add configs/inventory_rule.json
   git commit -m "inventory-worker用の個別監視設定を追加"
   git push -u origin feature/add-inventory-rule
   ```

3. GitHubでPR画面を開くと、編集したファイルが完全に別れているため、最初から緑色の **`Able to merge`（自動マージ可能）** になります！マージして手元の `main` もPullしておきましょう。

---

## 🌟 チャレンジ課題

コンフリクト解消時のうっかりミス第1位は「`>>>>>>> main` の記号を1行消し忘れたまま保存してしまうこと」です。
手元で一時的に `configs/inventory_rule.json` に余計な文字を書き足して `python3 -m json.tool configs/inventory_rule.json` を走らせ、どんなエラーが出るか体験してから `git checkout -- configs/inventory_rule.json` で綺麗な状態に戻してみましょう。

これで第2コマは完了です！次からはいよいよAWS・アプリのログの中身を読み解いていきます。
