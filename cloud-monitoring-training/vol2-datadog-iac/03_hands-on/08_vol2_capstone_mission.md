# 第8コマ：Vol.2 総仕上げミニ演習（監視構築・Monitor JSONエクスポート・PR提出）（約40分）

ここまで7コマの実践、本当にお疲れ様でした！
最終コマでは、Vol.2で学んだ知識を総動員して **マルチサービス監視の総合テスト** を行い、Datadog上に作ったモニター定義を **JSONとしてエクスポート＆匿名化チェック** してGitHubへPull Request提出します。
（※ここでエクスポートしたMonitor JSONは、次巻 **Vol.3『Terraform×Datadogチーム運用編』** でHCLコードへ変換する設計図としてそのまま活躍します！）

---

## 📂 ミッション要件の確認

VS Codeで以下の2ファイルを開いてゴールを確認してください。
1. **ミッション要件定義書**：`05_playground/missions/vol2_capstone/mission_brief.md`
2. **提出レポート雛形**：`05_playground/missions/vol2_capstone/report_template.md`

---

## Step 1. 提出用ブランチを作成し、総仕上げシナリオのログを流す

`vol2-datadog-iac` 直下で作業ブランチを作成します。

```bash
git checkout main
git pull origin main
git checkout -b feature/vol2-capstone-submission
mkdir -p exports reports
cp 05_playground/missions/vol2_capstone/report_template.md reports/vol2_capstone_report.md
```

続けて、総仕上げ検証用のログシナリオ `capstone_inventory` をDatadogへ送信します。

```bash
python3 05_playground/scripts/send_datadog_logs.py --scenario capstone_inventory
```
*(※オフライン環境の方は、`python3 05_playground/scripts/send_datadog_logs.py --scenario capstone_inventory --dry-run --save-jsonl tmp_out/capstone.jsonl` のあと、`python3 05_playground/scripts/simulate_pipeline_offline.py --logs tmp_out/capstone.jsonl --show-enriched` を実行してパイプライン結合と2グループの発報を確認してください！)*

1〜3分ほど待って第6コマで作成したモニター画面を開くと、Multi Alertの力によって以下の **2つの本番障害グループが同時に独立して検知** され、一方でリトライ途中（`prod-inv-01`）や検証環境（`stg-inv-01`）のノイズが綺麗に弾かれていることが確認できます！
- `service:inventory-worker, host:prod-inv-02`（`INVENTORY_SYNC_FAIL` 4件 ➔ 担当：`inventory-app-team`）
- `service:shipping-gateway, host:prod-ship-01`（レガシーテキストログからGrok抽出された `SHP_AUTH_401` 3件 ➔ 担当：`logistics-ops-team`）

---

## Step 2. 成果物①：Datadog Monitor を JSON エクスポートし匿名化＆品質検査を通す

1. Datadogのモニター詳細画面右上の **歯車アイコン（Settings） ➔ `Export`**（または `Manage Monitors` 一覧の右端メニューから `Export`）をクリックし、JSONをコピーまたはダウンロードして **`vol2-datadog-iac/exports/novamart_prod_error_monitor.json`** として保存します。
   - *(※オフライン環境の方は、`cp 05_playground/missions/vol2_capstone/sample_exported_monitor_template.json exports/novamart_prod_error_monitor.json` で雛形をコピーし、第6コマのクエリ・Multi Alert `by("service,host")`・`{{#is_alert}}` 通知文面を満たすようにVS Codeで編集して保存してください。)*

2. **個人メールアドレスの自動マスクと全6項目の品質チェック** を実行します！
   ```bash
   python3 05_playground/scripts/sanitize_and_validate_monitor.py      --file exports/novamart_prod_error_monitor.json      --sanitize
   ```
   全6項目すべてに **`✅`** が付き、`🎉 すべての品質・セキュリティ基準をクリアしています！` と表示されることを確認してください。

---

## Step 3. 成果物②：Terraform の環境別変数（`.tfvars`）に `inventory-worker` を追加する

第2コマで作成した `terraform_work/step2/` フォルダへ移動し、`envs/stg.tfvars` と `envs/prod.tfvars` の両方の `services = { ... }` の中に `inventory-worker` を追加します（設定値は `mission_brief.md` の成果物②を参照）。

編集したら、必ず自動整形とバリデーションを通しましょう！

```bash
cd terraform_work/step2
terraform fmt -recursive
terraform validate
terraform plan -var-file="envs/stg.tfvars"
cd ../..
```
`Plan: 6 to add, 0 to change, 0 to destroy.`（3サービス×2リソース）とエラーなく表示されればTerraform側の課題もクリアです！（※`plan` 確認のみでOKなので `.tfstate` は作られません。）

---

## Step 4. 成果物③：レポートを記入し、機密混入がないか確認して PR 提出！

1. `reports/vol2_capstone_report.md` を開いて全3セクション（パイプライン構成、Multi Alert確認結果、`prod-inv-02` メンテ時のDowntime安全設計）を記入して保存します。
2. コミット前に **`git status` で `.env` や `.tfstate` が混ざっていないこと** を必ず指差し確認します！
   ```bash
   git status
   git add exports/novamart_prod_error_monitor.json terraform_work/step2/envs/ reports/vol2_capstone_report.md
   git commit -m "Vol.2 総仕上げ：本番Multi AlertモニターJSON・tfvars更新・検証レポートを提出"
   git push -u origin feature/vol2-capstone-submission
   ```
3. GitHub上で Pull Request を作成し、`Files changed` にAPIキーや個人メールアドレスが含まれていないことをセルフレビューして提出（自己研鑽の方はマージまで）完了です！

---

## 🎓 Vol.2 修了！次巻（Vol.3）へ向けて

**Vol.2 全8コマの完走、おめでとうございます！！**
あなたは以下の実戦スキルを手に入れました。

- Terraform の `init / fmt / validate / plan / apply` と変数分離（`.tfvars`）、`plan` の `~` と `-/+` の安全確認ができる
- APIキーを `.env` と `.gitignore` で安全に守りながら外部API連携ができる
- Datadog上でレガシーログの **Grokパース・標準リマップ** と **Reference Tables（CSVマスター）連携** を構築できる
- **Multi Alert（`by {service,host}`）**・**スコープ限定Downtime**・**Log Explorerファセット切り分け** を実践できる

> [!IMPORTANT]
> **Datadog 14日間無料トライアルをご利用中の方へ**
> 無料トライアルの残り日数があるうちに、ぜひ続けて隣のフォルダ **`vol3-terraform-ops/`（Vol.3：Terraform×Datadogチーム運用編）** へ進みましょう！今回 `exports/` に書き出したモニターを本物のTerraform（HCL）コードへ変換し、GUI手動変更（ドリフト）の検知や `.tf` コンフリクト解消を体験していきます！
