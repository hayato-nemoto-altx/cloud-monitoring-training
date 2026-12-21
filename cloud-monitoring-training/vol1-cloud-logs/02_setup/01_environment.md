# 0から道具を揃えよう（環境構築編）

ハンズオンを始める前に、あなたのパソコンに基本の道具を揃えます。
Vol.1はDockerなどの重いソフトを使わず、すべて **無料（クレジットカード登録不要）** かつ軽量なツールだけで最後まで完走できます。

> [!TIP]
> すでにPCに入っているツールはそのステップを飛ばしてOKです。途中でエラーが出たら `[04_trouble/04_qa.md](../04_trouble/04_qa.md)` を確認してください！

---

## 今回揃える道具一覧（全5つ＋任意1つ）

1. **GitHubアカウント**（コードの保管・Pull Request作成用）
2. **VS Code**（ファイル編集＆ターミナル操作用のエディタ）
3. **WSL2（Ubuntu）** ※Windowsの方のみ（Macの方は標準ターミナルでOK）
4. **Git**（バージョン管理本体）
5. **Python 3**（ログ集計・監視ルール検証スクリプトの実行用 ※追加ライブラリ不要）
6. **SourceTree** ※任意（Gitのブランチを画面で見たい方向け）

---

## Step 1：GitHubアカウントの作成

1. [GitHub公式サイト](https://github.com/) にアクセスし、右上の **「Sign up」** から無料アカウントを作成します（すでにアカウントをお持ちの方はそのままでOKです）。
2. ブラウザでログインできることを確認しておきます。

---

## Step 2：VS Code のインストール

1. [VS Code公式サイト](https://code.visualstudio.com/download) から、お使いのOS（Windows / Mac）向けのインストーラーをダウンロードしてインストールします。
2. 起動後、左側の拡張機能アイコン（四角が4つ並んだマーク）から `Japanese Language Pack for Visual Studio Code` をインストールするとメニューが日本語になります。

---

## Step 3：ターミナル環境の準備（Windowsの方はWSL2を導入）

クラウド・インフラ領域のツール（Vol.2以降で使うTerraformなど）はLinuxコマンドで動かすのが標準です。Macの方は最初からLinuxに近いターミナルが使えるため、そのままStep 4へ進んでください。

### 🪟 Windowsの方：WSL2（Ubuntu）の有効化（初回のみ・約5分）
1. スタートボタンを右クリック ➔ **「ターミナル（管理者）」** または **「PowerShell（管理者）」** を開きます。
2. 以下のコマンドを実行します。
   ```powershell
   wsl --install
   ```
3. 完了メッセージが出たら、パソコンを **再起動** します。
4. 再起動後に自動でUbuntuの黒い画面が開くので、任意の **英小文字のユーザー名** と **パスワード** を設定します（※パスワード入力中は画面に文字が表示されませんが、入力は受け付けられているのでそのままEnterを押してください）。
5. VS Codeを開き、左側の拡張機能検索で **`WSL`**（Microsoft公式）をインストールします。
6. VS Code左下の **`><`** アイコンをクリック ➔ **「WSLへの接続」** を選ぶと、VS Codeの中から直接Ubuntu（Linux）環境を操作できるようになります！

> [!TIP]
> **ここから先のコマンド操作は、すべてVS Codeの「統合ターミナル」で行います。**
> 開き方：VS Code上部メニューの `表示` ➔ `ターミナル`（ショートカット：`Ctrl + @` または ``Ctrl + Shift + @``）。

---

## Step 4：Git の初期設定と GitHub 認証トークンの準備

### ① Gitのバージョン確認（入っていなければインストール）
VS Codeの統合ターミナルで以下を実行します。
```bash
git --version
```
※もし `command not found` と表示された場合：
- **Windows (WSL2)**：`sudo apt update && sudo apt install -y git`
- **Mac**：`xcode-select --install`

### ② 自分の名前とメールアドレスの登録
> [!IMPORTANT]
> メールアドレスは、必ず **GitHubアカウントに登録しているものと同じアドレス** を設定してください。

```bash
git config --global user.name "あなたの名前（ローマ字推奨）"
git config --global user.email "あなたのメールアドレス@example.com"
git config --global init.defaultBranch main
```

### ③ GitHub アクセストークン（PAT）の発行
GitHubへHTTPSでPushする際、ログインパスワードの代わりに **Personal Access Token（アクセストークン）** を使用します。
1. GitHub右上のプロフィールアイコン ➔ **Settings** ➔ 左メニュー最下部の **Developer settings** を開きます。
2. **Personal access tokens** ➔ **Tokens (classic)** ➔ **Generate new token (classic)** をクリックします。
3. Noteに `vol1-training` など分かりやすい名前を入力し、Expiration（有効期限）を `90 days`、Select scopesで **`repo` にチェック** を入れて最下部の **Generate token** を押します。
4. 表示された `ghp_...` で始まる文字列をコピーし、安全なメモに控えます（※画面を閉じると再表示できません）。`git push` 実行時にPasswordを聞かれたら、このトークンを貼り付けてください。

---

## Step 5：Python 3 の動作確認

同梱の演習スクリプトはすべて **Python 3の標準機能のみ** で作られているため、面倒な外部パッケージ（`pip install` 等）の導入は一切不要です。以下のコマンドで `Python 3.x.x` と表示されればOKです！

```bash
python3 --version
```
※WSL2で万が一入っていない場合：`sudo apt update && sudo apt install -y python3`

---

## Step 6：（任意）SourceTree のインストール

Gitのブランチ履歴をグラフィカルな画面で操作したい方は、[SourceTree公式サイト](https://www.sourcetreeapp.com/) からインストールしておきましょう。
なお、VS Code標準の「ソース管理パネル（左側の枝分かれアイコン）」やターミナルのコマンドだけでも全コマ問題なく進められます。

---

## 🎉 準備完了チェック！

ターミナルで以下の2行がエラーなく動けば準備完了です。

```bash
git --version
python3 --version
```

さっそく `[03_hands-on/01_first_repo_and_pr.md](../03_hands-on/01_first_repo_and_pr.md)` を開いて、第1コマを始めましょう！
