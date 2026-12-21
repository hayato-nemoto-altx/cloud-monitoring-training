# Vol.2 演習の目的と進め方

Vol.1の完走お疲れ様でした！
Vol.1ではローカルのJSONファイルとシミュレータを使って「どんなアラートを鳴らすべきか」という設計の芯を作りました。この **Vol.2** では、いよいよ世界中のクラウド現場で使われている **Terraform** と **Datadog** を自分の手で動かします。

---

## 🎯 Vol.2 修了時のゴール

全8コマを終えると、以下の実務スキルが身につきます。

1. **Terraform（HCL）の基本操作と `plan` 差分の安全確認**
   - `init` ➔ `fmt` ➔ `validate` ➔ `plan` ➔ `apply` の基本サイクルを回せる。
   - 変数ファイル（`.tfvars`）で検証（`stg`）と本番（`prod`）の設定を切り替え、`plan` 出力から「安全な更新（`~`）」と「危険な再作成（`-/+`）」を見分けられる。
2. **APIキーを絶対に漏洩させない機密管理**
   - `.env` と `.gitignore` を使い、GitHubへAPIキーを一切コミットせずに外部APIと連携できる。
3. **Datadog Log Pipeline と Reference Tables によるログ整形・情報付与**
   - 文字列だけのレガシーログを **Grok Parser** で構造化し、標準属性（Status / Service）へマッピングできる。
   - **Reference Tables（CSVマスター）** を使って、ログ内のエラーコードから「担当チーム名」や「初動手順ヒント」を自動付与（Enrichment）できる。
4. **Multi Alert モニター・Downtime（静観設定）・Log Explorer 切り分け**
   - `by {service,host}` のマルチアラートと `{{#is_alert}}` 条件分岐変数を使った実用的なモニターを構築できる。
   - メンテナンス対象だけをピンポイントで静観する **Downtimeスコープ設計** と、Log Explorerのファセット集計による障害原因の高速切り分けができる。

---

## 🛒 舞台のアップデート：NovaMart に配送ゲートウェイが追加！

Vol.1でおなじみの架空ECサイト **NovaMart** に、今回は外部の配送業者と通信するレガシーシステム **`shipping-gateway`** が加わります。

```text
[ユーザー] ──▶ web-frontend
                  ├──▶ order-api（JSONログ出力）
                  ├──▶ payment-service（JSONログ出力）
                  ├──▶ shipping-gateway（★非JSONの1行テキストログを出力！）
                  └──▶ inventory-worker / sales-report-batch
```

現場では「新しいサービスは綺麗なJSONログを出してくれるけれど、昔から動いている一部のシステムは1行のテキストログしか出してくれない」「エラーコードだけでは、どのチームに連絡すべきか分からない」という課題が頻繁に起きます。これをDatadogのパイプラインとマスターCSVで鮮やかに解決していきましょう！

---

## 📂 モノレポ構成での作業ディレクトリの注意

- Vol.2 のコマンドを実行するときは、必ずターミナルで **`cd vol2-datadog-iac`** に移動した状態で実行してください。
- Gitリポジトリの管理（`.git`）は一番上の `cloud-monitoring-training/` にあるため、`vol2-datadog-iac/` の中では `git init` を実行しないでください。
- 詳しいモノレポ運用ルールは `[../../docs/03_monorepo_study_guide.md](../../docs/03_monorepo_study_guide.md)` を参照してください。
