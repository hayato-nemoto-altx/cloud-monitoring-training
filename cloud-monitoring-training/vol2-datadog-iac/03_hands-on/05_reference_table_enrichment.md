# 第5コマ：Reference Tables（CSVマスター連携）による担当チーム・初動ヒント自動付与（約35分）

第4コマで、どんなログからも `error_code`（例：`DB_CONNECTION_TIMEOUT` や `SHP_503`）を綺麗に抽出できるようになりました。
しかし、深夜の運用当番が知りたいのはコード名よりも **「で、これはどの担当チームに連絡して、最初に何を確認すればいいの？」** という情報です。

第5コマでは、Datadogの **Reference Tables（リファレンステーブル）** にCSVのエラーコード台帳をアップロードし、アプリを1行も改修せずにログへ担当チーム名と初動対応ヒントを自動付与（Enrichment）する実践スキルを習得します！

---

## Step 1. アップロードするエラーコード台帳CSVの中身を確認する

VS Codeで `05_playground/sample_data/error_catalog.csv` を開いて中身を確認しましょう。

```csv
error_code,owner_team,severity_tier,customer_impact,runbook_hint
DB_CONNECTION_TIMEOUT,platform-db-team,tier1,注文確定および在庫引当が失敗します,RDS接続数上限と直近のスロークエリを確認してください
PAY_GW_503,payment-sre-team,tier1,クレジットカード決済が完了できません,外部決済ゲートウェイの障害情報とリトライ状況を確認してください
SHP_503,logistics-ops-team,tier2,配送伝票の自動連携が遅延します(注文自体は受付済),配送キャリアAPIの応答状況を確認し夜間再連携キューを確認してください
...
```
1列目の `error_code` を検索キー（Primary Key）として、担当チーム（`owner_team`）や初動ヒント（`runbook_hint`）が紐づいています。

---

## Step 2. Datadog に Reference Table を作成して CSV を登録する

1. Datadog左メニューの **`Integrations` ➔ `Reference Tables`** を開きます（またはキーボードの `Ctrl + K` / `Cmd + K` の検索窓に `Reference Tables` と打つと一発で開けます！）。
2. **`+ New Reference Table`**（初回は `+ Create Your First Table`）をクリックします。
3. データソースとして **`Upload File`（Local CSV）** を選択し、手元の `vol2-datadog-iac/05_playground/sample_data/error_catalog.csv` をアップロードします。
   - *(※Windows WSL2環境でブラウザからWSL内のファイルを選びにくい場合は、エクスプローラーの左メニュー一番下にある `Linux` ➔ `Ubuntu` から辿るか、VS Code左のファイル一覧で `error_catalog.csv` を右クリック ➔ `ダウンロード` / デスクトップへコピーして選択すると簡単です！)*
4. 設定項目を入力します。
   - **Table Name**：`novamart_error_catalog`
   - **Primary Key**：**`error_code`** を選択
5. **`Save`** を押すと、数秒〜1分ほどで7行のマスターテーブルが作成されます！

---

## Step 3. Log Pipeline に「Lookup Processor」を追加して合体させる

第4コマで作った `NovaMart Log Pipeline`（`Logs ➔ Pipelines`）を開き、**Grok Parser よりも後ろ（一番下）** の位置で **`+ Add Processor`** を押します（※先にGrokで `error_code` を取り出してから照合するため、順番が大事です！）。

### Lookup Processor ①：担当チーム名（`owner_team`）の自動付与
1. **Processor type**：**`Lookup Processor`**
2. **Name**：`Enrich owner_team from error_catalog`
3. **Lookup table source**：**`Reference Table`** を選択
   - Reference Table：**`novamart_error_catalog`**
   - Value column（取得する列）：**`owner_team`**
4. **Set source attribute**（ログ側の照合キー）：**`error_code`**
5. **Set target attribute**（ログに新しく追加する属性名）：**`owner_team`**
6. **`Create`** を押します。

### Lookup Processor ②：初動対応ヒント（`runbook_hint`）の自動付与
同じ手順でもう1つ **`Lookup Processor`** を追加します。
- **Name**：`Enrich runbook_hint from error_catalog`
- **Reference Table**：`novamart_error_catalog`（Value column：**`runbook_hint`**）
- **Set source attribute**：**`error_code`**
- **Set target attribute**：**`runbook_hint`**
を入力して **`Create`** を押します！

---

## Step 4. ログを送信して、マスター情報が自動合体するか確かめる！

ターミナルで、JSONログとレガシーログの両方を送信してみましょう。

```bash
python3 05_playground/scripts/send_datadog_logs.py --scenario mixed_baseline
python3 05_playground/scripts/send_datadog_logs.py --scenario legacy_shipping
```
*(※オフライン環境の方は、`python3 05_playground/scripts/send_datadog_logs.py --scenario legacy_shipping --dry-run --save-jsonl tmp_out/legacy.jsonl` のあとに `python3 05_playground/scripts/simulate_pipeline_offline.py --logs tmp_out/legacy.jsonl --show-enriched` を実行すると同じ結合結果を確認できます！)*

1分ほど待って `Logs ➔ Explorer` で新しく届いた `ERROR` ログをクリックしてみてください！
生のログには1文字も含まれていなかった **`owner_team: "logistics-ops-team"`** と **`runbook_hint: "配送キャリアAPIの応答状況を確認し..."`** が、自動的に属性として付与されています！

---

## 🌟 チャレンジ課題：マスター更新の運用体験

実務でも「組織変更で担当チーム名が変わった」「監視対象のCSVマスターに1行追加したい」という定期メンテナンスがよく発生します。
Datadogの `Reference Tables` 画面で `novamart_error_catalog` を開き、**`Edit Table`** ボタンから `SHP_503` の `owner_team` を `shipping-sre-team` に書き換えて **`Save Version`** を押したあと、もう一度 `legacy_shipping` ログを送ってみましょう（反映まで1〜2分かかる場合があります）。アプリを一切再デプロイせずにログの付与情報が変わる感動を体験できます！（確認後は `logistics-ops-team` に戻しておきましょう。）

これで第5コマは完了です！次の第6コマでは、このリッチになったログを使って本番用 **Multi Alert モニター** を構築します。
