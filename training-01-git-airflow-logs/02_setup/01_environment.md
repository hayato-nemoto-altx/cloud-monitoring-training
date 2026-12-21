# 0から道具を揃えよう（環境構築編）

ハンズオンを始める前に、あなたのパソコンに基本の道具を揃えます。すべて **無料（クレジットカード登録不要）** で導入できます。

> [!TIP]
> すでにPCに入っているツールはそのステップを飛ばしてOKです。途中でエラーが出て詰まったら、遠慮なく `[04_trouble/04_qa.md](../04_trouble/04_qa.md)` を見るか先輩に声をかけてください！

---

## 今回揃える道具一覧（全6つ）

1. **GitHubアカウント**（コードの保管・PR作成用）
2. **VS Code**（コード編集＆ターミナル操作用のエディタ）
3. **WSL2（Ubuntu）** ※Windowsの方のみ（Macの方は標準ターミナルでOK）
4. **Git**（バージョン管理本体）
5. **SourceTree** ※任意（Gitを画面とグラフで見たい方向け）
6. **Python 3 ＆ Docker**（ログ調査スクリプト実行＆ローカルAirflow起動用）

---

## Step 1：GitHubアカウントの作成

1. [GitHub公式サイト](https://github.com/) にアクセスし、右上の **「Sign up」** から無料アカウントを作成します（会社指定のアカウントがある場合はそちらを使用してください）。
2. ブラウザでログインできることを確認しておきます。

---

## Step 2：VS Code のインストール

1. [VS Code公式サイト](https://code.visualstudio.com/download) から、お使いのOS（Windows / Mac）用のインストーラーをダウンロードしてインストールします。
2. 起動後、左側の拡張機能アイコン（四角が4つ並んだマーク）から `Japanese Language Pack for Visual Studio Code` を入れるとメニューが日本語になります。

---

## Step 3：ターミナル環境の準備（Windowsの方はWSL2を導入）

監視・インフラ現場のツール（今後のTerraformやAirflowなど）はLinuxコマンドで動かすのが標準です。Macの方はそのままStep 4へ進んでください。

### 🪟 Windowsの方：WSL2（Ubuntu）の有効化（初回のみ・約5分）
1. スタートボタンを右クリック ➔ **「ターミナル（管理者）」** または **「PowerShell（管理者）」** を開きます。
2. 以下のコマンドを実行します。
   ```powershell
   wsl --install
   ```
3. 完了メッセージが出たら、パソコンを **再起動** します。
4. 再起動後に自動でUbuntuの黒い画面が開くので、好きな **英小文字のユーザー名** と **パスワード** を設定します（※パスワード入力中は画面に文字が表示されませんが、ちゃんと入力されているのでそのままEnterを押してください）。
5. VS Codeを開き、左側の拡張機能検索で **`WSL`**（Microsoft公式）をインストールします。
6. VS Code左下の緑色（または青色）の **`><`** アイコンをクリック ➔ **「WSLへの接続」** を選ぶと、VS Codeの中から直接Linux（Ubuntu）環境を操作できるようになります！

> [!TIP]
> **ここから先のコマンド操作は、すべてVS Codeの「統合ターミナル」で行います。**
> 開き方：VS Code上部メニューの `表示` ➔ `ターミナル`（ショートカット：`Ctrl + @` または ``Ctrl + Shift + @``）。

---

## Step 4：Git の確認・初期設定と GitHub 認証

Ubuntu（WSL2）やMacには最初から `git` が入っていることが多いです。VS Codeのターミナルで以下を順番に実行します。

### ① バージョン確認（入っていなければインストール）
```bash
git --version
```
※もし「command not found」と出た場合：
- **Windows (WSL2)**：`sudo apt update && sudo apt install -y git`
- **Mac**：`xcode-select --install`（または `brew install git`）

### ② 自分の名前とメールアドレスの登録
> [!IMPORTANT]
> メールアドレスは、**GitHubアカウントに登録しているメールアドレスと同じもの** を設定してください。

```bash
git config --global user.name "あなたの名前（ローマ字推奨）"
git config --global user.email "あなたのメールアドレス@example.com"
git config --global init.defaultBranch main
```

### ③ GitHub用のアクセストークン（PAT）準備（HTTPSでPushするために必要）
現在のGitHubは、コマンドやSourceTreeからPushする際にログインパスワードの代わりとして **Personal Access Token（トークン）** を使います。
1. GitHub右上の自分のアイコン ➔ **Settings** ➔ 左メニュー一番下の **Developer settings** を開きます。
2. **Personal access tokens** ➔ **Tokens (classic)**（または Fine-grained tokens）➔ **Generate new token (classic)** を選びます。
3. Noteに `training-pc` など分かりやすい名前を入れ、Expiration（有効期限）を `90 days`、Select scopesで **`repo` にチェック** を入れて一番下の **Generate token** を押します。
4. 表示された `ghp_...` で始まる文字列をコピーし、安全なメモに控えておきます（※画面を閉じると二度と表示されません！）。次回 `git push` 時にPasswordを聞かれたら、このトークンを貼り付けます。

---

## Step 5：（任意）SourceTree のインストール

ブランチの枝分かれを目で見ながら操作したい方は、[SourceTree公式サイト](https://www.sourcetreeapp.com/) からインストールしておきましょう。
- WindowsでWSL2内のフォルダを開く場合や、社内PCの制限でSourceTreeが入れにくい場合は、**VS Code標準の「ソース管理（左側の枝分かれアイコン）」やターミナル（CLI）だけでも全コマ問題なく完走できます**。

---

## Step 6：Python 3 と Docker の準備

### ① Python 3 の確認
ターミナルで以下を実行し、`Python 3.x.x` と表示されればOKです（同梱スクリプトはすべてPython標準機能だけで動くよう作っているため、追加パッケージのインストールは不要です！）。
```bash
python3 --version
```
※WSL2で入っていない場合：`sudo apt update && sudo apt install -y python3`

### ② Docker の導入（第5・6コマのローカルAirflowで使用）
- **個人PC・開発用PCの場合**：[Docker Desktop公式サイト](https://www.docker.com/products/docker-desktop/) から **Docker Desktop**（個人学習・小規模利用は無料）をインストールして起動します。Windowsの方は Docker Desktop の `Settings > Resources > WSL Integration` で Ubuntu がONになっていることを確認してください。
- **WSL2内に直接無料の Docker Engine を入れる場合（Docker Desktopのライセンス制限がある企業環境向け）**：
  WSL2のUbuntuターミナルで以下を実行すると、オープンソースのDocker Engineを直接導入できます。
  ```bash
  sudo apt update
  sudo apt install -y docker.io docker-compose-v2
  sudo usermod -aG docker $USER
  sudo service docker start
  ```
  （※`usermod` 実行後は一度VS CodeまたはWSLターミナルを開き直してください）

動作確認コマンド：
```bash
docker --version
docker compose version
```

> [!NOTE]
> **社内貸与PCのセキュリティ制限等でどうしてもDockerがインストールできない場合**
> 安心してください！第5・6コマのAirflow演習には、DockerなしでもPython3だけでDAG・Taskの実行・リトライ・失敗ログ出力をそっくり体験できる **ローカルシミュレータ（`05_playground/scripts/run_local_dag_sim.py`）** も同梱しています。環境制限で学習が止まることはありません。

---

## 🎉 準備完了チェック！

ターミナルで以下の2行がエラーなく表示されれば準備万端です。

```bash
git --version
python3 --version
```

さあ、`[03_hands-on/01_first_repo_and_branch.md](../03_hands-on/01_first_repo_and_branch.md)` を開いて、第1コマへ出発しましょう！
