# Vol.4 の道具を揃えよう（Docker・SnowSQL・RSA鍵生成ツールの準備）

Vol.1〜Vol.3で準備した **VS Code・Git・WSL2（Windowsの方）・Python 3・Terraform CLI** に加え、Vol.4では **Docker**（第1コマのローカルAirflow用）、**OpenSSL**（第2コマのRSAキーペア生成用）、および **SnowSQL CLI**（第3〜4コマのSnowflakeクエリ検証用）を準備します。すべて無料で導入できます。

> [!NOTE]
> **社内PCの権限制限等で Docker や SnowSQL がインストールできない場合**
> 心配いりません！Vol.4にはPython 3標準機能（内蔵 `sqlite3` 等）だけで動く **ローカルAirflowシミュレータ** と **擬似SnowSQL＆カスタムメトリクス検証ツール** が同梱されているため、追加ソフトが入れられない環境でも全7コマを最後まで完走できます。導入できるものだけセットアップして第1コマへ進んでください。

---

## Step 1：Docker の準備（第1コマのローカルAirflowで使用）

- **個人PC・開発用PCの場合**：[Docker Desktop公式サイト](https://www.docker.com/products/docker-desktop/) からDocker Desktop（個人学習・小規模利用は無料）をインストールして起動します。Windowsの方は `Settings > Resources > WSL Integration` で Ubuntu がONになっていることを確認してください。
- **Windows WSL2（Ubuntu）内に直接無料の Docker Engine を入れる場合**：
  ```bash
  sudo apt-get update
  sudo apt-get install -y docker.io docker-compose-v2
  sudo usermod -aG docker $USER
  sudo service docker start
  ```
  （※`usermod` 実行後は一度ターミナルを開き直してください。）

動作確認：
```bash
docker --version
docker compose version
```

---

## Step 2：OpenSSL の確認（第2コマのRSAキーペア認証で使用）

Ubuntu（WSL2）やMacには最初から `openssl` が入っていることがほとんどです。以下のコマンドでバージョンが表示されればOKです。

```bash
openssl version
```
（※万が一入っていない場合は `sudo apt-get update && sudo apt-get install -y openssl` で導入できます。）

---

## Step 3：SnowSQL CLI（`snowsql`）のインストール

お使いのOSに合わせてインストールします。（※Snowflake無料トライアルアカウントの作成自体は第2コマで行うため、ここではコマンドが入るかどうかの準備だけでOKです。）

### 🪟 Windows（WSL2 / Ubuntu Linux）の方
Snowflake公式のLinux用インストーラー（シェルスクリプト）をダウンロードして実行します。

```bash
# 最新安定版ブートストラップのダウンロード（例: 1.3系 linux_x86_64）
curl -O [https://sfc-repo.snowflakecomputing.com/snowsql/bootstrap/1.3/linux_x86_64/snowsql-1.3.2-linux_x86_64.bash](https://sfc-repo.snowflakecomputing.com/snowsql/bootstrap/1.3/linux_x86_64/snowsql-1.3.2-linux_x86_64.bash)

# インストーラーを実行（デフォルトの ~/bin 等へ配置されます。案内に沿って Enter / y を入力）
SNOWSQL_DEST=~/bin SNOWSQL_LOGIN_SHELL=~/.bashrc bash snowsql-1.3.2-linux_x86_64.bash

# 設定を反映し、ダウンロードしたインストーラー本体は削除
source ~/.bashrc
rm -f snowsql-1.3.2-linux_x86_64.bash
```
（※最新のバージョン番号やURLは [Snowflake公式 SnowSQL ダウンロードページ](https://developers.snowflake.com/snowsql/) からも確認できます。）

### 🍎 Mac の方（Homebrew Cask）
ターミナルで以下を実行します。
```bash
brew install --cask snowflake-snowsql
```
（または上記公式ダウンロードページから macOS 用の `.pkg` インストーラーを取得して実行します。）

### 動作確認
```bash
snowsql -v
```
`Version: 1.x.x` と表示されればインストール完了です！（初回実行時は最新クライアントモジュールの自動ダウンロードが数秒走ります。）

---

## 🎉 準備完了チェック！

ターミナルで `vol4-data-platform` フォルダへ移動しておきましょう。

```bash
cd vol4-data-platform
python3 --version
terraform -version
```

準備ができたら、`[03_hands-on/01_airflow_dag_and_task_monitoring.md](../03_hands-on/01_airflow_dag_and_task_monitoring.md)` を開いて第1コマからスタートしましょう！
