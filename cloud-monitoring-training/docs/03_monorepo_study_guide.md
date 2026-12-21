# 03. モノレポでの学習の進め方（ディレクトリ移動・Git運用ルール）

このリポジトリ（`cloud-monitoring-training`）は、全4巻の教材を1つのGitリポジトリにまとめた **モノレポ（Monorepo）構成** になっています。
迷わずスムーズに手を動かせるよう、最初にこのページの3つのルールだけ押さえておきましょう！

---

## ルール1：自分専用の Private リポジトリを作って進める

みんなが共有している元の教材リポジトリに直接自分の解答ブランチをPushしてしまうと、他の受講者のネタバレになったりブランチが混線したりします。必ず **自分専用のPrivateリポジトリ** を作って作業してください。

### パターンA：GitHub上で `Use this template` ボタンが使える場合（推奨）
1. 配布元リポジトリ右上の緑色の **`Use this template`** ➔ **`Create a new repository`** をクリックします。
2. Repository name に `my-cloud-monitoring-training` と入力し、公開範囲を **`Private`** にして作成します。
3. 作成した自分のリポジトリのURLをクローンして学習スタートです！
   ```bash
   git clone https://github.com/<あなたのユーザー名>/my-cloud-monitoring-training.git
   cd my-cloud-monitoring-training
   ```

### パターンB：手元のZIPファイルを解凍して始める場合
1. GitHub右上の `+` ➔ `New repository` から、空の **`Private`** リポジトリ `my-cloud-monitoring-training` を作成します（README等は追加しない空の状態）。
2. 解凍した `cloud-monitoring-training` フォルダをVS Codeで開き、ターミナルで初回Pushを行います。
   ```bash
   git init -b main
   git add .
   git commit -m "Initial commit: cloud-monitoring-training"
   git remote add origin https://github.com/<あなたのユーザー名>/my-cloud-monitoring-training.git
   git push -u origin main
   ```

> [!IMPORTANT]
> **サブフォルダ（`vol1-cloud-logs/` など）の中では絶対に `git init` を実行しないでください！**
> Gitの管理（`.git`）は、一番上の `cloud-monitoring-training` フォルダに1つだけあるのが正しい状態です。

---

## ルール2：コマンドは「今取り組んでいる巻のフォルダ」に移動してから打つ

各巻のハンズオン手順書に書かれている `python3 05_playground/...` や `cp 05_playground/...` などのコマンドは、すべて **その巻のフォルダ直下をカレントディレクトリ（現在地）として実行する前提** で書かれています。

作業を始めるときは、最初にターミナルで対象の巻へ `cd` で移動してください。

```bash
# Vol.1 に取り組むとき
cd vol1-cloud-logs

# 現在地の確認（README.md や 03_hands-on, 05_playground が見えればOK！）
ls
```

- **ちなみに Git コマンド（`git checkout` / `git add` / `git commit` / `git push`）は？**
  - `vol1-cloud-logs` フォルダの中にいたまま、手順書通りに `git add configs/services.json` や `git push` を実行してまったく問題ありません！Gitが自動的に親リポジトリを認識して記録してくれます。
- **次の巻（Vol.2など）へ移るときは？**
  - `cd ../vol2-datadog-iac` で隣のフォルダへ移動します。

---

## ルール3：ブランチ命名と Pull Request（PR）の基本サイクル

全4巻を通して、`main` ブランチを直接書き換えず、以下のサイクルを反復して体で覚えます。

1. **作業前に必ず `main` を最新化する**
   ```bash
   git checkout main
   git pull origin main
   ```
2. **分かりやすい名前でブランチを切る**
   - おすすめの命名例：`feature/vol1-add-payment`、`feature/vol2-log-pipeline`、`fix/vol1-order-alert` のように、どの巻の何の作業か分かる名前にすると後から見返しやすくなります。
3. **編集したらコミット前に必ず構文・動作チェックを通す**
   - JSONなら `python3 -m json.tool ...`、Terraform（Vol.2〜3）なら `terraform fmt` / `terraform validate` を通す習慣をつけましょう。
4. **GitHubで Pull Request を作り、`Files changed` でセルフレビューしてからマージする**
   - 「意図しないファイルを混ぜていないか」「APIキー等の機密情報が紛れていないか」を自分の目でチェックしてから `main` へマージし、最後に手元の `main` を `git pull` で最新化します。
