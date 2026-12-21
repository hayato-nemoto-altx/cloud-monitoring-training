# 第1コマ：GitHubリポジトリ作成と初めてのPull Request（約30分）

お疲れ様です！いよいよ実践ハンズオンのスタートです。
第1コマでは、自分専用の練習用リポジトリをGitHubに作り、現場の基本ルールである **「`main` を直接触らず、ブランチを切って Pull Request（PR）でマージする」** 一連の流れを体験します。

---

## Step 1. 自分専用の練習リポジトリをGitHubに作る

まずはGitHub上に、このVol.1で自由に実験するための「自分専用の箱」を用意します。

### パターンA：先輩から「テンプレートリポジトリURL」をもらっている場合
1. 配布されたテンプレートリポジトリの画面右上にある緑色の **`Use this template`** ➔ **`Create a new repository`** を押します。
2. Repository name に `my-vol1-training`（または指定の名前）を入力し、公開範囲を **`Private`（非公開）** にして **`Create repository`** を押します。
3. これで教材一式が入った自分専用リポジトリの完成です！そのまま **Step 2** へ進んでください。

### パターンB：手元のZIPファイルを解凍して0から始める場合
1. GitHub画面右上の **`+`** ➔ **`New repository`** を押します。
2. Repository name に `my-vol1-training` と入力し、公開範囲を **`Private`** にします。
3. **「Add a README file」のチェックは外したまま（空っぽのまま）**、**`Create repository`** を押します。
4. PC上で解凍した `training-01-git-airflow-logs` フォルダを **VS Code** で開き（`ファイル` ➔ `フォルダーを開く`）、統合ターミナルで以下を実行してGitHubへ初回登録します。

```bash
git init -b main
git add .
git commit -m "Vol.1 演習スタート"
git remote add origin https://github.com/<あなたのユーザー名>/my-vol1-training.git
git push -u origin main
```
（※パスワードを聞かれたら、環境構築編で発行したアクセストークン `ghp_...` を貼り付けます）

---

## Step 2. リポジトリを手元のPCに準備する（パターンAの方のみ）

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

## Step 3. ブランチを切って「監視対象システム」を1件追加する

ここからが現場の日常作業のシミュレーションです！
「新しく **営業DX（`eigyo_dx`）** というシステムの監視を担当することになったので、システム台帳 `systems.json` に追記してPRを出してください」という依頼が来たとします。

### ① 作業用ブランチ `feature/add-eigyo-dx` を作る
- **SourceTreeの場合**：上部メニューの「ブランチ」ボタンを押し、新規ブランチ欄に `feature/add-eigyo-dx` と入力して「ブランチを作成」を押します。
- **ターミナル（CLI）の場合**：
  ```bash
  git checkout -b feature/add-eigyo-dx
  ```

### ② スターター設定ファイルをコピーして編集する
練習用フォルダ `monitors` を作り、`05_playground/sample_configs/systems.json` をコピーして編集します。

```bash
mkdir -p monitors
cp 05_playground/sample_configs/systems.json monitors/systems.json
```

VS Codeで `monitors/systems.json` を開きます。現在は `hubble` と `hakuryuu` の2件が入っていますね。`hakuryuu` のブロックの後ろにカンマ `,` を付け、`eigyo_dx` を追加して保存します。

```json
{
  "platform": "data-observability-core",
  "updated_at": "2026-04-01",
  "systems": [
    {
      "system_code": "hubble",
      "display_name": "Hubble データ基盤",
      "env": ["stg", "prd"],
      "primary_channel": "#alert-hubble"
    },
    {
      "system_code": "hakuryuu",
      "display_name": "HAKURYUU 連携基盤",
      "env": ["stg", "prd"],
      "primary_channel": "#alert-hakuryuu"
    },
    {
      "system_code": "eigyo_dx",
      "display_name": "営業DX 分析基盤",
      "env": ["stg", "prd"],
      "primary_channel": "#alert-eigyo-dx"
    }
  ]
}
```

### ③ JSONの構文ミスがないかコマンド一発で検査する（プロの習慣！）
コミットする前に、カンマ抜けやカッコ閉じ忘れがないかターミナルでチェックしましょう。

```bash
python3 -m json.tool monitors/systems.json
```
綺麗に整形されたJSONが表示されれば構文OKです！（もし `Expecting ',' delimiter` などの英語エラーが出たら、その行の前後のカンマ `,` を確認しましょう。）

---

## Step 4. コミット・プッシュして Pull Request（PR）をマージする

### ① コミット＆プッシュ
- **SourceTreeの場合**：「未ステージングのファイル」にある `monitors/systems.json` を「すべてステージ」➔ 下のメッセージ欄に `営業DXを監視対象システム台帳に追加` と入力して「コミット」➔ 上部の「プッシュ」から `feature/add-eigyo-dx` にチェックを入れてプッシュ！
- **ターミナル（CLI）の場合**：
  ```bash
  git add monitors/systems.json
  git commit -m "営業DXを監視対象システム台帳に追加"
  git push -u origin feature/add-eigyo-dx
  ```

### ② GitHubでPRを作成してセルフレビュー＆マージ
1. ブラウザで自分のGitHubリポジトリを開くと、黄色い帯で **`Compare & pull request`** ボタンが出ているのでクリックします。
2. **`Files changed`** タブを開き、自分が追加した緑色の行にタイポや余計な差分がないか自分の目で確認（セルフレビュー）します。
3. 問題なければ **`Create pull request`** を押し、続けて緑色の **`Merge pull request`** ➔ **`Confirm merge`** を押します！

> [!IMPORTANT]
> **マージしたあとの必須ルーティン！**
> GitHub上で `main` が新しくなっても、あなたの手元のパソコンの `main` はまだ古いままです。マージが終わったら必ず手元で `main` に戻って **Pull** する癖をつけましょう！
> ```bash
> git checkout main
> git pull origin main
> ```

---

## 🌟 チャレンジ課題（余裕がある人はやってみよう！）

もう一度 `main` から新しいブランチ `feature/add-avalon` を切り、`monitors/systems.json` に4つ目のシステム **`avalon`（表示名：`AVALON 共通DB基盤`、通知先：`#alert-avalon`）** を追加して、構文チェック ➔ プッシュ ➔ PR作成 ➔ マージ ➔ ローカル `main` のPull まで、今度は見ないで1周通してみましょう！

ここまでできたら第1コマはバッチリ完了です。お疲れ様でした！
