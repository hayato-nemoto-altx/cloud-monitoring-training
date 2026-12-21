# 04. 管理者・メンター向け運用＆レビューガイド

このドキュメントは、本リポジトリ（`cloud-monitoring-training`）をチーム内の育成教材や自己研鑽テンプレートとして管理・配布する担当者向けの運用手順書です。

---

## 1. 初回セットアップ（GitHubへの登録とTemplate化）

1. `cloud-monitoring-training.zip` をPC上で解凍します。
2. GitHub（個人またはOrganization配下）で新規リポジトリ **`cloud-monitoring-training`** を **Private**・**空の状態（README / .gitignore なし）** で作成します。
3. 解凍した `cloud-monitoring-training` フォルダ直下で以下を実行し、初回Pushを行います。
   ```bash
   git init -b main
   git add .
   git commit -m "Initial commit: cloud-monitoring-training monorepo (docs + Vol.1)"
   git remote add origin https://github.com/<組織名またはユーザー名>/cloud-monitoring-training.git
   git push -u origin main
   ```
4. GitHubリポジトリの **`Settings`** ➔ **`General`** を開き、一番上の **`Template repository`** にチェックを入れます。
   - これにより、受講者は **`Use this template`** ボタン1つで履歴のきれいな自分専用リポジトリを複製でき、元の教材リポジトリを誤って書き換えてしまう事故を防げます。

---

## 2. 今後の巻（Vol.2 〜 Vol.4）をモノレポへ追加する手順

Vol.2以降のZIPファイルが作成されたら、以下の手順で既存の `cloud-monitoring-training` リポジトリへそのまま追加できます。

1. `cloud-monitoring-training` のローカルリポジトリで `main` を最新化し、追加用ブランチを切ります。
   ```bash
   git checkout main
   git pull origin main
   git checkout -b docs/add-vol2-datadog-iac
   ```
2. 新しい巻のZIP（例：`vol2-datadog-iac.zip`）を解凍し、`cloud-monitoring-training/vol2-datadog-iac/` フォルダの位置に配置（既存のプレースホルダー `README.md` を上書き）します。
3. トップページの `README.md` のステータス表記（`🚧 順次追加` ➔ `✅ 収録済`）を更新し、コミット＆PRマージします。
   ```bash
   git add vol2-datadog-iac README.md
   git commit -m "Add Vol.2: IaC basics and Datadog monitoring hands-on"
   git push -u origin docs/add-vol2-datadog-iac
   ```

> [!TIP]
> **すでに受講を開始しているメンバーがいる場合**
> 受講者が自分の練習リポジトリに後から追加された `vol2-datadog-iac/` を取り込みたい場合は、解凍した `vol2-datadog-iac/` フォルダを自分のリポジトリにコピーしてコミットするか、テンプレート元リポジトリを `upstream` として `git fetch upstream && git checkout upstream/main -- vol2-datadog-iac` で簡単に取り込めます。

---

## 3. 各巻の修了レビュー観点（メンター用チェックリスト）

OJT入場前のスキル確認として利用する場合、各巻の最終コマ（総仕上げ演習）で受講者が作成した **Pull Request（PR）** を以下の観点でレビューすると効果的です。

### ✅ Vol.1（Git＆クラウドログ監視基礎編）の合格基準
- [ ] `main` ブランチへの直接Pushではなく、作業ブランチからPRが作成されているか。
- [ ] `vol1-cloud-logs/monitors/sales_report_batch_monitor.json` が正しいJSON構文で書かれているか。
- [ ] 環境分離（`env: "prod"`）、リトライ途中除外（`only_final_failure: true`）、正常仕様スキップ除外（`NO_ORDERS_IN_WINDOW`）が設定され、**誤報0件** になっているか。
- [ ] `include_error_codes` を決め打ちせず空配列 `[]` にすることで、`error_code: null` のLambdaメモリ不足クラッシュを含む **本番障害3件すべてを漏れなく検知** できているか。
- [ ] 通知テンプレートに `{{env}}`・`{{service}}`・`{{host}}`・`{{message}}` と具体的な初動対応ステップが含まれているか。

### ✅ Vol.2 〜 Vol.4 の主な確認観点（順次追加）
- **Vol.2**：Datadog上でJSONログの属性抽出パイプライン、マルチアラートモニター、スコープを限定したDowntimeを自力で構築し、Explorerでログ差分を説明できるか。
- **Vol.3**：APIキー等の機密情報を一切Gitに含めず（`.tfvars` 分離）、HCLコード化・`terraform plan` 差分確認・コンフリクトおよびドリフト解消を安全に完遂できるか。
- **Vol.4**：DAGとTaskの階層やDWHのデータ鮮度波及を理解したうえで、根拠ある仕様提案コメント・定量的な影響調査レポート・切り戻し基準入りのリリース手順書を作成できるか。
