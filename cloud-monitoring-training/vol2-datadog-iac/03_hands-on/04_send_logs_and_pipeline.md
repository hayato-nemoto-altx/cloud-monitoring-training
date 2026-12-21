# 第4コマ：HTTP APIによるログ送信と Log Pipeline（Grokパース・標準属性リマップ）（約35分）

モダンなマイクロサービスは最初から綺麗なJSONログを出してくれますが、実務のシステムには **「スペース区切りの1行テキストしか出せないレガシー機器・外部連携ゲートウェイ」** が必ず混ざっています。
第4コマでは、JSONログと非JSONテキストログの両方をDatadogへ送り、**Log Pipeline（Grok Parser ＋ Remapper）** を使ってテキストログから必要な属性を完璧に抽出・標準化する技を身につけます！

---

## Step 1. JSONログとレガシーテキストログを送信して違いを観察する

`vol2-datadog-iac` 直下のターミナルで、以下の2つのシナリオを順番に送信します。

```bash
# ① JSON形式のログ（order-api / payment-service）を4件送信
python3 05_playground/scripts/send_datadog_logs.py --scenario mixed_baseline

# ② 非JSONの1行テキストログ（shipping-gateway）を4件送信
python3 05_playground/scripts/send_datadog_logs.py --scenario legacy_shipping
```
*(※オフライン環境の方は `--dry-run --save-jsonl tmp_out/legacy.jsonl` を付けて生成し、後半で `simulate_pipeline_offline.py` を使って確認できます。)*

1分ほど待って、Datadogの **`Logs` ➔ `Explorer`** を開いて見比べてみましょう！
- `source:novamart-app` で検索すると、`order-api` や `payment-service` のログはJSONなので、最初から `Service` 列も `Status`（赤のERROR・黄のWARN）も綺麗に認識されています。
- 一方、**`source:novamart-legacy`** で検索してみてください！
  ```text
  2026-11-15T05:10:12Z [ERROR] svc=shipping-gateway env=prod host=prod-ship-01 carrier=FASTEXPRESS code=SHP_503 latency=4520ms msg="Carrier API upstream timeout"
  ```
  本文に `[ERROR]` や `svc=shipping-gateway`、`code=SHP_503` と書いてあるにもかかわらず、**ただの1本の文字列** として扱われているため、Statusが `INFO`（青）のままになったり、`@error_code:SHP_503` や `@latency_ms:>3000` で検索することが一切できません。これをパイプラインで解決します！

---

## Step 2. Datadog 上にカスタム Log Pipeline を作成する

1. 左メニューの **`Logs` ➔ `Pipelines`**（または `Logs > Configuration > Pipelines`）を開きます。
2. **`+ New Pipeline`** ボタンをクリックします。
   - **Filter**：`source:(novamart-app OR novamart-legacy)`
   - **Name**：`NovaMart Log Pipeline`
   を入力して **`Create`** を押します。

---

## Step 3. Grok Parser でテキストログを属性に分解する

作成した `NovaMart Log Pipeline` の中にある **`+ Add Processor`** を押し、1つ目のプロセッサとしてテキストを分解する **Grok Parser** を追加します。

1. **Select the processor type**：`Grok Parser`
2. **Name the processor**：`Parse shipping-gateway text logs`
3. **Log samples** 欄に、`05_playground/sample_data/legacy_shipping_samples.txt` の中身（3行）をそのままコピー＆ペーストします。
4. **Define parsing rules** 欄に、以下のルールを貼り付けます。

```text
shipping_text_rule %{date("yyyy-MM-dd'T'HH:mm:ss'Z'"):timestamp} \[%{word:level}\] svc=%{notSpace:svc} env=%{word:env} host=%{notSpace:host} carrier=%{word:carrier} code=%{word:error_code} latency=%{integer:latency_ms}ms msg="%{data:msg}"
```

貼り付けた瞬間、画面下のサンプルプレビューに緑色の **`MATCHED`** マークがつき、`level: "ERROR"`, `carrier: "FASTEXPRESS"`, `error_code: "SHP_503"`, `latency_ms: 4520`（数値型！）へと鮮やかに分解されるのを確認したら **`Create`** を押します！

---

## Step 4. Remapper で Datadog の公式標準属性へ昇格させる

Grokで分解しただけでは、`svc` や `level`、`msg` はまだ独自キーのままです。続けて **`+ Add Processor`** から以下の3つの標準リマッパーを追加しましょう（各30秒で作れます！）。

1. **Status Remapper**（ログの色と重要度を正しくする）
   - Processor type：**`Status Remapper`**
   - Name：`Map level to official status`
   - Set status attribute(s)：**`level`** を入力して `Create`
2. **Service Remapper**（Service列に正しく表示させる）
   - Processor type：**`Service Remapper`**
   - Name：`Map svc to official service`
   - Set service attribute(s)：**`svc`** を入力して `Create`
3. **Message Remapper**（一覧の本文を読みやすくする）
   - Processor type：**`Message Remapper`**
   - Name：`Map msg to official message`
   - Set message attribute(s)：**`msg`** を入力して `Create`

---

## Step 5. 再送信してパイプラインの威力を確認する！

座学で学んだ通り、パイプラインは **保存後に新しく届いたログ** に適用されます。もう一度レガシーログを送信しましょう！

```bash
python3 05_playground/scripts/send_datadog_logs.py --scenario legacy_shipping
```

`Logs` ➔ `Explorer` をリロードして新しく届いたログを見ると、なんと！
- 先ほど青色だったログが、赤色の **`ERROR`**・黄色の **`WARN`** に正しく色分けされ、`Service` 列にも **`shipping-gateway`** が表示されています！
- さらに検索バーで **`service:shipping-gateway @latency_ms:>3000`** と検索すると、4,000ms超えのタイムアウトログだけがピタッと抽出できるようになりました！

---

## 🌟 チャレンジ課題

Log Explorerで今抽出した `shipping-gateway` のログをクリックし、右側パネルの `@latency_ms` の横にある歯車（または項目クリック）から **`Create facet for @latency_ms`（Measureとして登録）** を試してみましょう。左側のサイドバーにスライダーが出現し、マウス操作だけで応答時間の範囲絞り込みができるようになります！

これで第4コマは完了です。次の第5コマでは、この `error_code` にCSV台帳から「担当チーム名と初動対応ヒント」を自動合体させます！
