# 第3コマ：Datadog公式無料ラボ予習と「14日間無料トライアル」安全な初期設定（約35分）

いよいよこのコマから **Datadog** に触れていきます！
前半で「いつでも期限なしで使える公式学習サイト」を確認したあと、後半で **Datadog 14日間無料トライアル（クレジットカード不要）** を開設し、APIキーを一切Gitに漏らさずに手元のPythonスクリプトから最初のログを届ける疎通テストまで完了させます。

> [!WARNING]
> **始める前のスケジュール確認！**
> Step 2 で無料トライアルを登録すると、本日から **14日間** のカウントダウンが始まります。向こう2週間で「Vol.2の残り（第4〜8コマ）＋次巻Vol.3」を進められるタイミングであることを確認してから Step 2 へ進んでください。（※まだ時期をずらしたい場合や社内プロキシ制限がある場合は、末尾のオフラインドライラン手順で先に進むことも可能です。）

---

## Step 1. 期限なしで使える「Datadog Learning Center」を知っておく（約10分）

トライアル登録の前に、[Datadog Learning Center（公式無料ラボ）](https://learn.datadoghq.com/) をブラウザで開いてブックマークしておきましょう。

- 無料アカウントを作るだけで、Datadogが用意した一時的な演習用サンドボックス環境をブラウザ上で何度でも無料で触れます。
- 特に **`Getting Started with Log Management`** や **`Getting Started with Monitors`** は、トライアル期間が終わったあとの復習にもずっと使える心強い味方です。

---

## Step 2. ★Datadog 14日間無料トライアルを開設する

1. [Datadog公式サイト](https://www.datadoghq.com/) 右上の **`GET STARTED FREE`（無料で始める）** をクリックします。
2. 登録フォームを入力します。
   - **Region（データセンターの場所）**：特別な指定がなければ **`Asia Pacific (Tokyo - AP1)`**（またはデフォルトのUSリージョン）を選択します（※選んだリージョンによって後の `DD_SITE` が決まります）。
   - 氏名・メールアドレス・会社/組織名（個人学習の場合は所属名や `Personal-Training` 等）・パスワードを入力して進みます（クレジットカード入力は不要です）。
3. 登録直後に表示されるアンケート画面（使っている技術スタック等）は適当に選択して `Next` で進みます。
4. **「Install your first Datadog Agent（エージェントのインストール）」画面が出たら要注意！**
   - 今回は自分のPC本体に常駐エージェントをインストールする必要はありません（HTTP APIで綺麗な練習ログだけを送るため、PCを汚さずに済みます）。
   - 画面右上または下部にある **`Skip`（または左メニューの `Logs` アイコン）** をクリックして、メインダッシュボードへ抜けてください。

---

## Step 3. 自分の `DD_SITE` と `API Key` を確認する

### ① ブラウザのURL欄を見て `DD_SITE` を特定する
今開いているDatadog画面のブラウザURL欄を見て、以下の表から自分の **`DD_SITE`** をメモします。

| ブラウザのURLの先頭 | `.env` に書く `DD_SITE` の値 |
| :--- | :--- |
| `https://ap1.datadoghq.com/...`（東京 AP1） | **`ap1.datadoghq.com`** |
| `https://ap2.datadoghq.com/...`（シドニー AP2） | **`ap2.datadoghq.com`** |
| `https://app.datadoghq.com/...`（米国 US1） | **`datadoghq.com`**（※`app.` を除く！） |
| `https://us3.datadoghq.com/...`（米国 US3） | **`us3.datadoghq.com`** |
| `https://us5.datadoghq.com/...`（米国 US5） | **`us5.datadoghq.com`** |
| `https://app.datadoghq.eu/...`（欧州 EU1） | **`datadoghq.eu`**（※`app.` を除く！） |

### ② API Key を取得（または新規作成）する
1. Datadog画面左下の自分のアカウントアイコンにマウスを乗せ、**`Organization Settings`** を開きます。
2. 左メニューの **`Access` ➔ `API Keys`** をクリックします（`Application Keys` と間違えないよう注意！）。
3. 右上の **`+ New Key`** を押し、名前に `vol2-training` と入力して **`Create Key`** を押し、**`Copy`** ボタンでキー文字列をコピーします。

### ③ Log Management の初回有効化チェック
左メニューの **`Logs` ➔ `Explorer`** を一度クリックして開いておきます。もし初回案内画面（「Get Started」等）が出たらボタンを押して検索画面が見える状態にしておきましょう。

---

## Step 4. `.env` に安全に保存して疎通テストを実行する

ターミナルで `vol2-datadog-iac` 直下にいることを確認し、`.env.example` を `.env` にコピーします。

```bash
cp 05_playground/.env.example .env
```

VS Codeで `vol2-datadog-iac/.env` を開き、先ほど控えた `DD_API_KEY` と `DD_SITE` に書き換えて保存します。

```ini
DD_API_KEY=ここにコピーした32文字のAPIキーを貼り付け
DD_SITE=ap1.datadoghq.com
```

### 🔒 最初に必ず「Gitで無視されているか」を確認する！（最重要セキュリティ習慣）
```bash
git status
```
一覧の中に **`.env` が表示されていないこと** を自分の目で確認してください！`.gitignore` で保護されているため、うっかりGitHubへAPIキーをPushしてしまう事故が防がれています。

### 🚀 疎通確認スクリプトを実行！
```bash
python3 05_playground/scripts/check_dd_connection.py
```
（※オフライン環境・トライアル未開始の方は `--dry-run` を付けて実行してください。）

**`✅ 送信成功！ HTTPステータス: 202 (Accepted)`** と表示されたら大成功です！
1〜2分ほど待ってからDatadog画面の **`Logs` ➔ `Explorer`** を開き、上部検索バーに `service:novamart-connection-check` と入力してみてください。あなたの手元のPCから送った最初のログ **`Hello Datadog! Vol.2 API connection check succeeded.`** が画面に表示されていれば開通完了です！（※もし403エラーや非表示になる場合は `[04_trouble/04_qa.md](../04_trouble/04_qa.md)` のQ4・Q5を確認してください。）

---

## 🌟 チャレンジ課題

Log Explorerに表示された `Hello Datadog!` のログを1回クリックして、右側からスライドして出てくる詳細パネル（Side Panel）を隅々まで観察してみましょう。`Tags` 欄に `env:dev` や `project:novamart` が付き、下部のJSON属性欄に `message` や `timestamp` が綺麗に分解されて入っているのが確認できます！

これで第3コマは完了です。次の第4コマでは、バラバラな形式のログを美しく整える「Log Pipeline」を構築します！
