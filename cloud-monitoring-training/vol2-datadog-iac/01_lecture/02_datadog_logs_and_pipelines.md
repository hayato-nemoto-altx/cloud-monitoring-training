# 座学②：Datadogのログ収集とパイプライン（Tag・Attribute・Reference Tables）

第3コマ後半から実際に触る **Datadog（データドッグ）** は、サーバーメトリクス・ログ・APM（トレース）・外形監視などを1つの画面で横断的に扱えるオブザーバビリティ（可観測性）SaaSです。まずはログ周りの最重要概念を押さえましょう。

---

## 1. Datadog における「Tag（タグ）」と「Attribute（属性）」の違い

Datadogの検索バー（Log Explorer）を使いこなすカギは、**先頭に `@` を付けるかどうか** の違いにあります。

| 種類 | 代表例 | 検索するときの書き方 | 役割 |
| :--- | :--- | :--- | :--- |
| **Tag（タグ）＆予約済み標準属性** | `env`, `service`, `source`, `host`, `status` | **`@` を付けない**<br>例：`env:prod service:order-api status:error` | メトリクス・ログ・モニター・ダッシュボードを跨いで共通で使われる「公式の背番号」 |
| **Custom Attribute（カスタム属性）** | JSON内の独自項目（`error_code`, `latency_ms`, `retry.is_final_attempt` 等） | **先頭に `@` を付ける**<br>例：`@error_code:DB_TIMEOUT @latency_ms:>3000` | 各アプリケーションやログ固有の詳細データ |

> [!TIP]
> 「あれ、JSONの中に `error_code` があるのに `error_code:SHP_503` で検索しても0件になるぞ？」と思ったら、**先頭の `@` 忘れ（正しくは `@error_code:SHP_503`）** を疑ってください！これを知っているだけで調査スピードが倍になります。

---

## 2. Log Pipeline（ログパイプライン）とは？

アプリやAWSから届いたばかりの「生のログ」は、形式がバラバラなことがあります。Datadogがログを受け取って検索インデックスに保存するまでの間に、**ベルトコンベアのように順番に整形・加工する仕組み** が **Log Pipeline** です。

```text
[生のログ着信]
   │
   ▼ ① Grok Parser（文字列の分解）
   "2026-11-10 [ERROR] svc=shipping-gateway code=SHP_503" ➔ level="ERROR", svc="shipping-gateway", code="SHP_503" に分解！
   │
   ▼ ② Remapper（標準属性への昇格）
   独自キー `svc` をDatadog公式の `service` へ、`level` を公式の `status` へ紐づけ！
   │
   ▼ ③ Lookup Processor × Reference Table（マスター情報の自動付与）
   `error_code: SHP_503` をCSV台帳と照合し、`owner_team: "logistics-sre"`, `runbook_hint: "..."` を自動追記！
   │
   ▼ [Log Explorer に保存・モニターで監視判定！]
```

> [!IMPORTANT]
> **パイプラインは「これから新しく届くログ」に対してだけ動きます！**
> パイプラインを作る前に送信済みの古いログを後から遡って書き換えることはできません。そのため、パイプラインを編集したら **「もう一度テストログを送信して、新しく届いたログで整形結果を確認する」** のがDatadog運用の基本リズムです。

---

## 3. Reference Tables（リファレンステーブル）が現場で重宝される理由

エラーログの中に `"error_code": "PAY_GW_503"` とだけ書かれていても、夜間の当番メンバーは「これってどのチームが担当？お客様にどんな影響があるの？」がすぐには分かりません。

かといって、担当チーム名や対応メモが変わるたびにアプリケーションのソースコードを書き換えて再デプロイするのは大変です。
**Reference Tables** にCSVで「エラーコード対応表（マスターデータ）」をアップロードしてパイプラインの **Lookup Processor** と繋いでおけば、**アプリを一切改修せずに、CSV表を1行直すだけでログやアラート通知に最新の担当チーム名・初動ヒントを自動合体** させることができます。第5コマで実際に構築してみましょう！
