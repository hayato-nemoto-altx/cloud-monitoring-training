# 第1コマ：GitHubリポジトリ作成と初めてのPull Request（約30分）

お疲れ様です！いよいよ実践ハンズオンのスタートです。
第1コマでは、自分専用の練習リポジトリをGitHubに作り、チーム開発の基本ルールである **「`main` ブランチを直接触らず、作業ブランチを切って Pull Request（PR）でマージする」** 一連の流れを体験します。

---

## Step 1. 自分専用の練習リポジトリをGitHubに用意する

まずはGitHub上に、このVol.1で自由に実験するための「自分専用のリポジトリ」を作ります。

### パターンA：テンプレートリポジトリのURLが共有されている場合
1. 共有されたテンプレートリポジトリ画面右上の緑色の **`Use this template`** ➔ **`Create a new repository`** をクリックします。
2. Repository name に `my-vol1-training` と入力し、公開範囲を **`Private`（非公開）** にして **`Create repository`** を押します。
3. これで教材一式が入った自分専用リポジトリの完成です！続けて **Step 2** で手元のPCにクローンします。

### パターンB：手元のZIPファイルを解凍して0から始める場合
1. GitHub画面右上の **`+`** ➔ **`New repository`** をクリックします。
2. Repository name に `my-vol1-training` と入力し、公開範囲を **`Private`** にします。
3. **「Add a README file」のチェックは外したまま（空の状態）** で **`Create repository`** を押します。
4. PC上で解凍した `training-01-git-cloud-logs` フォルダを **VS Code** で開き（`ファイル` ➔ `フォルダーを開く`）、統合ターミナルで以下を実行してGitHubへ初回プッシュします。

```bash
git init -b main
git add .
git commit -m "Vol.1 演習スタート"
git remote add origin https://github.com/<あなたのユーザー名>/my-vol1-training.git
git push -u origin main
```
（※Passwordを聞かれたら、環境構築編で発行したアクセストークン `ghp_...` を貼り付けます）

---

## Step 2. リポジトリを手元のPCにクローンする（パターンAの方のみ）

パターンAでGitHub上にリポジトリを作った方は、手元のPCへクローン（複製）してきます。
1. GitHubのリポジトリ画面にある緑色の **`<> Code`** ボタンから、HTTPSのURLをコピーします。
2. **SourceTreeで行う場合**：「クローン」タブを開き、コピーしたURLと保存先フォルダを指定して「クローン」を押します。
3. **ターミナル（CLI）で行う場合**：
   ```bash
   git clone コピーしたURL
   cd my-vol1-training
   ```
4. クローンしたフォルダを **VS Code** で開きます。

---

## Step 3. ブランチを切って「監視対象サービス」を1件追加する

ここからが実践シミュレーションです！
架空ECサイト「NovaMart」に、決済を担う **`payment-service`**（AWS Lambda上で稼働）が追加されました。サービス管理台帳 `configs/services.json` に追記して Pull Request を出してみましょう。

### ① 作業用ブランチ `feature/add-payment-service` を作る
- **SourceTreeの場合**：上部の「ブランチ」ボタンを押し、新規ブランチ欄に `feature/add-payment-service` と入力して「ブランチを作成」を押します。
- **ターミナル（CLI）の場合**：
  ```bash
  git checkout -b feature/add-payment-service
  ```

### ② スターター設定ファイルをコピーして編集する
練習用フォルダ `configs` を作り、`05_playground/sample_configs/services.json` をコピーします。

```bash
mkdir -p configs
cp 05_playground/sample_configs/services.json configs/services.json
```

VS Codeで `configs/services.json` を開きます。現在は `web-frontend` と `order-api` の2件が登録されています。`order-api` の `{ ... }` の後ろにカンマ `,` を付け、3件目として `payment-service` を追加して保存しましょう。

```json
{
  "project": "novamart-platform",
  "updated_at": "2026-04-01",
  "services": [
    {
      "service": "web-frontend",
      "description": "NovaMart Webストア画面",
      "platform": "aws.ecs",
      "alert_channel": "#alert-novamart-web"
    },
    {
      "service": "order-api",
      "description": "注文受付・カート処理API",
      "platform": "aws.ecs",
      "alert_channel": "#alert-novamart-order"
    },
    {
      "service": "payment-service",
      "description": "クレジットカード決済連携サービス",
      "platform": "aws.lambda",
      "alert_channel": "#alert-novamart-payment"
    }
  ]
}
```

### ③ JSONの構文エラーがないかコマンドで検査する
設定ファイルを書き換えたあと、カンマの抜けやカッコの閉じ忘れに気づかずコミットしてしまうのはよくあるミスです。以下のコマンドで構文チェックを通す習慣をつけましょう！

```bash
python3 -m json.tool configs/services.json
```
エラーが出ずに整形されたJSONが表示されれば合格です！

---

## Step 4. コミット・プッシュして Pull Request（PR）をマージする

### ① コミット＆プッシュ
- **SourceTreeの場合**：「未ステージングのファイル」の `configs/services.json` を「すべてステージ」➔ メッセージ欄に `payment-serviceを監視対象台帳に追加` と入力して「コミット」➔「プッシュ」から `feature/add-payment-service` を送り出します。
- **ターミナル（CLI）の場合**：
  ```bash
  git add configs/services.json
  git commit -m "payment-serviceを監視対象台帳に追加"
  git push -u origin feature/add-payment-service
  ```

### ② GitHubでPRを作成・セルフレビューしてマージ
1. ブラウザでGitHubリポジトリを開き、黄色い帯の **`Compare & pull request`** をクリックします。
2. **`Files changed`** タブを開き、追加した緑色の行にスペルミスや不要な変更がないか自分の目で確認（セルフレビュー）します。
3. **`Create pull request`** を押し、続けて **`Merge pull request`** ➔ **`Confirm merge`** で `main` に合流させます！

> [!IMPORTANT]
> **マージ直後の必須ルーティン！**
> GitHub上の `main` が更新されても、手元のパソコンの `main` はまだ古いままです。マージしたら必ず手元で `main` に切り替えて **Pull** しておきましょう。
> ```bash
> git checkout main
> git pull origin main
> ```

---

## 🌟 チャレンジ課題

もう一度 `main` から新しいブランチ `feature/add-inventory-worker` を切り、`configs/services.json` に4件目のサービス **`inventory-worker`（説明：`在庫引当ワーカー`、platform：`aws.ec2`、通知先：`#alert-novamart-infra`）** を追加して、構文チェック ➔ プッシュ ➔ PR作成 ➔ マージ ➔ ローカル `main` のPull まで、手順を見ずに1周通してみましょう！

ここまで終わったら第1コマは完了です。お疲れ様でした！
