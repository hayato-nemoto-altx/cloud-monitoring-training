# 第2コマ：1人2役で「コンフリクト」を味わい、ファイル分割で防ぐ（約35分）

複数人で監視コードをメンテナンスしていると、必ず一度は遭遇するのが **コンフリクト（競合）** です。
本番案件のリリース直前に初めて遭遇すると焦ってしまうため、ここで1人2役（AさんとBさん）を演じて **「わざとコンフリクトを起こして冷静に直す技」** と **「そもそもコンフリクトが起きないファイル分割の設計」** を両方マスターしましょう！

---

## 前半戦：コンフリクトをわざと起こして手で直す

### Step 1. 土台となる共通設定ファイルを `main` に入れる
まずは最新化した `main` ブランチで、共通の監視ルールファイル `monitors/alert_rules.json` を用意してプッシュしておきます。

```bash
git checkout main
git pull origin main
cp 05_playground/sample_configs/alert_rules.json monitors/alert_rules.json
git add monitors/alert_rules.json
git commit -m "共通ストレージ監視ルールの初期ファイルを追加"
git push origin main
```

### Step 2. 【Aさんの作業】閾値を `80%` に変更して先にマージする
1. `main` から新しいブランチ `feature/rule-a` を作ります。
   ```bash
   git checkout -b feature/rule-a
   ```
2. `monitors/alert_rules.json` を開き、`"critical_threshold": 85,` の行を **`80`** に、`"notify_to"` を **`"@slack-ops-team-a"`** に書き換えて保存します。
   ```json
   {
     "monitor_name": "共通ストレージひっ迫監視",
     "target_tag": "account_tag:common",
     "warning_threshold": 75,
     "critical_threshold": 80,
     "notify_to": "@slack-ops-team-a"
   }
   ```
3. コミット＆プッシュし、GitHub上でPRを作って **そのまま `main` へマージ** します。
   ```bash
   git add monitors/alert_rules.json
   git commit -m "Aさん：危険閾値を80%に引き下げ"
   git push -u origin feature/rule-a
   ```
   （※ブラウザでPR作成 ➔ `Merge pull request` まで完了させてください！）

### Step 3. 【Bさんの作業】古い `main` から同じ行を編集する
次は、Aさんがマージしたことをまだ知らない「Bさん」になりきります。

1. 手元で `main` ブランチに戻ります。
   ```bash
   git checkout main
   ```
   > [!WARNING]
   > **超重要：ここでは絶対に `git pull` を押さないでください！**
   > あえて手元の古い `main`（閾値が `85` のままの状態）からブランチを切ることで、同時編集のすれ違いを再現します。（もしうっかりPullしてしまった場合は `[04_trouble/04_qa.md](../04_trouble/04_qa.md)` のQ2を見て戻せます！）

2. 古い `main` から新しいブランチ `feature/rule-b` を作ります。
   ```bash
   git checkout -b feature/rule-b
   ```
3. `monitors/alert_rules.json` を開き、同じ行を **`90`** と **`"@slack-ops-team-b"`** に書き換えて保存します。
   ```json
   {
     "monitor_name": "共通ストレージひっ迫監視",
     "target_tag": "account_tag:common",
     "warning_threshold": 75,
     "critical_threshold": 90,
     "notify_to": "@slack-ops-team-b"
   }
   ```
4. コミット＆プッシュして、GitHubでPR作成画面を開いてみてください。
   ```bash
   git add monitors/alert_rules.json
   git commit -m "Bさん：危険閾値を90%に変更"
   git push -u origin feature/rule-b
   ```

**【結果】** GitHubのPR画面に赤文字や警告で **`Can't automatically merge`（自動マージできません／This branch has conflicts that must be resolved）** と表示されました！これがコンフリクトです。

---

### Step 4. 手元のVS Codeでコンフリクトを安全に解消する

現場ではGitHubのブラウザ上で無理に直さず、**手元のPCで最新の `main` を取り込んで構文チェックを通す** のが鉄則です（リリース工程の「10.コンフリクト確認」で行う作業そのものです！）。

1. まず手元の `main` を最新状態に更新（Pull）します。
   ```bash
   git checkout main
   git pull origin main
   ```
2. Bさんの作業ブランチに戻り、最新の `main` を合流（マージ）させます。
   ```bash
   git checkout feature/rule-b
   git merge main
   ```
   （SourceTreeの場合は、`feature/rule-b` にいる状態で左メニューの `main` を右クリック ➔「現在のブランチに `main` をマージ」を選びます。）

3. VS Codeで `monitors/alert_rules.json` を開くと、以下のような衝突マーカーが出現しています。
   ```text
   <<<<<<< HEAD
     "critical_threshold": 90,
     "notify_to": "@slack-ops-team-b"
   =======
     "critical_threshold": 80,
     "notify_to": "@slack-ops-team-a"
   >>>>>>> main
   ```
   - `<<<<<<< HEAD` 〜 `=======` が自分のブランチ（Bさん）の変更
   - `=======` 〜 `>>>>>>> main` が最新 `main`（Aさん）の変更です。

4. 今回はチームで相談し「厳しい方の `80%` を採用し、通知先は両方（`@slack-ops-team-a @slack-ops-team-b`）にする」と決まった想定で、**`<<<` `===` `>>>` の記号行をすべて消して** 1つの正しいJSONに整えて保存します。
   ```json
   {
     "monitor_name": "共通ストレージひっ迫監視",
     "target_tag": "account_tag:common",
     "warning_threshold": 75,
     "critical_threshold": 80,
     "notify_to": "@slack-ops-team-a @slack-ops-team-b"
   }
   ```
5. **必ず構文チェックを通してから** コミット＆プッシュします！
   ```bash
   python3 -m json.tool monitors/alert_rules.json
   git add monitors/alert_rules.json
   git commit -m "mainとのコンフリクトを解消（閾値80%・通知先統合）"
   git push origin feature/rule-b
   ```
6. GitHubのPR画面に戻ると、緑色の **`Merge pull request`** が押せるようになっています！マージして、手元の `main` も `git checkout main && git pull origin main` で最新にしておきましょう。

---

## 後半戦：案件ごとにファイルを分けて「平和」を掴む

なぜ前半でコンフリクトが起きたかというと、1つのファイルに複数チーム・複数案件の設定を詰め込んでいたからです。実際のTerraformリポジトリでも、**案件ごとにファイル（`hakuryuu.tf` / `hubble.tf` 等）を分ける** ことで同時開発の衝突を防いでいます。

1. 最新化した `main` からブランチ `feature/hubble-monitor` を切り、`monitors/hubble.json` を新規作成してコミット＆プッシュ ➔ PRマージします（まだ手元の `main` はPullしないでおきます）。
   ```bash
   git checkout -b feature/hubble-monitor
   cat << 'EOF' > monitors/hubble.json
   {
     "account_tag": "hubble",
     "monitor_name": "Hubble MWAA CPU 80%監視",
     "critical_threshold": 80
   }
   EOF
   git add monitors/hubble.json
   git commit -m "Hubble用の監視定義ファイルを追加"
   git push -u origin feature/hubble-monitor
   ```
   （※GitHubでPRを作成してマージします）

2. 手元でわざとPullしていない古い `main` に戻り、別ブランチ `feature/hakuryuu-monitor` を切って、今度は別ファイル `monitors/hakuryuu.json` を作ってPRを出します。
   ```bash
   git checkout main
   # ⚠️ あえて git pull しない古い状態からスタート！
   git checkout -b feature/hakuryuu-monitor
   cat << 'EOF' > monitors/hakuryuu.json
   {
     "account_tag": "hakuryuu",
     "monitor_name": "HAKURYUU MWAA DAG失敗監視",
     "notify_to": "#alert-hakuryuu"
   }
   EOF
   git add monitors/hakuryuu.json
   git commit -m "HAKURYUU用の監視定義ファイルを追加"
   git push -u origin feature/hakuryuu-monitor
   ```

3. GitHubでPR画面を開いてみてください。古い `main` から切ったにもかかわらず、触っているファイルが `hubble.json` と `hakuryuu.json` で完全に分かれているため、最初から緑色の **`Able to merge`（自動マージ可能）** と表示されます！そのままマージして、`main` をPullしておきましょう。

---

## 🌟 チャレンジ課題

コンフリクト解消時に一番多いヒューマンエラーは **「`>>>>>>> main` の記号を1行消し忘れたまま保存してしまうこと」** や **「カンマ `,` が2つ連続してしまうこと」** です。
ローカルのブランチでわざと `monitors/hubble.json` の末尾にゴミ文字を入れて `python3 -m json.tool monitors/hubble.json` を実行し、どんなエラーメッセージが出るか確かめてから元に戻してみましょう（コミットしなくてOKです）。

これで第2コマは完了です！Gitへの苦手意識がかなり減ったはずです。
