# Vol.3 の道具を揃えよう（Application Key の発行と環境変数設定）

Terraform CLI、Git、Python 3 は Vol.1・Vol.2 で導入済みのものをそのまま使います。
Vol.3 を始めるために必要な準備は、Datadog上で **Application Key（管理操作用の鍵）** を1つ発行し、ターミナルに安全に読み込ませる設定だけです（約5分で完了します！）。

> [!TIP]
> **すでに Datadog 14日間無料トライアルが終了している方・オフライン環境の方へ**
> Step 1〜2 をスキップしてそのまま `[第1コマ](../03_hands-on/01_provider_auth_and_first_monitor.md)` へ進んでOKです！各コマに用意されているオフライン検証コマンド（`inspect_hcl_and_security.py` および `simulate_drift_and_plan.py`）を使って全8コマを完走できます。

---

## Step 1：Datadog で Application Key を新規発行する

Vol.2ではログ送信用に `API Key` を作りました。今回はTerraformからモニターやパイプラインを作成・編集するために **`Application Key`** を追加で発行します。

1. Datadog画面左下の自分のアカウントアイコン ➔ **`Organization Settings`** を開きます。
2. 左メニューの **`Access` ➔ `Application Keys`** をクリックします（※`API Keys` の1つ下にあります）。
3. 右上の **`+ New Key`** ボタンを押し、名前に `vol3-terraform` と入力して **`Create Key`** を押します。
4. 表示された **`Key`**（40文字前後の英数字）を **`Copy`** ボタンでコピーし、手元のメモに一時控えします。

---

## Step 2：`vol3-terraform-ops/.env` を作成する

ターミナルで `vol3-terraform-ops` フォルダへ移動し、雛形 `.env.example` を `.env` にコピーします。

```bash
cd vol3-terraform-ops
cp 05_playground/.env.example .env
```

VS Codeで `vol3-terraform-ops/.env` を開き、以下の3項目を記入して保存します（`DD_API_KEY` と `DD_SITE` は Vol.2 の `.env` と同じ値でOKです！）。

```ini
DD_API_KEY=あなたの32文字のAPIキー
DD_APP_KEY=今発行した40文字のApplicationキー
DD_SITE=ap1.datadoghq.com
```
（※ブラウザのURLが `app.datadoghq.com` なら `DD_SITE=datadoghq.com`、`us5.datadoghq.com` なら `DD_SITE=us5.datadoghq.com` に合わせてください。）

---

## Step 3：環境変数ローダーと認証チェッカーで開通確認する！

まず `git status` を実行し、**`.env` がGitの追跡対象に出てこないこと（`.gitignore` で守られていること）** を確認します。

```bash
git status
```

次に、同梱の環境変数ローダーを `source` コマンドで読み込み、認証診断スクリプトを実行します！

```bash
source 05_playground/scripts/load_dd_env.sh
python3 05_playground/scripts/check_dd_terraform_auth.py
```

画面に以下が表示されれば、TerraformからDatadogを操作する準備は100%完了です！
- `✅ DD_API_KEY / DD_APP_KEY / DD_HOST の環境変数セット完了`
- `✅ Application Key 認証＆モニター読み取り権限チェック成功！`

> [!IMPORTANT]
> **VS Codeやターミナルを一度閉じて開き直したときは？**
> `source` で読み込んだ環境変数は、そのターミナルウィンドウが開いている間だけ有効です（PC内に永続的なゴミを残さない安全な仕組みです）。別の日に続きをやるときは、`cd vol3-terraform-ops` のあとに **`source 05_playground/scripts/load_dd_env.sh`** を1行実行してから `terraform plan` 等を打ってください。

さあ、`[03_hands-on/01_provider_auth_and_first_monitor.md](../03_hands-on/01_provider_auth_and_first_monitor.md)` を開いて第1コマへ進みましょう！
