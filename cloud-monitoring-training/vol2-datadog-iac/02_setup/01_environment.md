# Vol.2 の道具を揃えよう（Terraform CLI の導入）

Vol.1で導入した **VS Code・Git・WSL2（Windowsの方）・Python 3** はそのまま引き続き使います。
Vol.2を始めるにあたって新しく追加インストールするソフトは **Terraform CLI**（とVS Codeの拡張機能）の1つだけです！すべて無料で数分で完了します。

> [!IMPORTANT]
> **ここではまだ Datadog の無料トライアル登録は行いません！**
> Datadogのサインアップは、Terraformの基礎練習（第1・2コマ）を終えたあとの **第3コマ後半** で案内します。

---

## Step 1：Terraform CLI のインストール

お使いの環境（Windows WSL2 または Mac）に合わせて、VS Codeの統合ターミナルで実行してください。

### 🪟 Windows（WSL2 / Ubuntu）の方
HashiCorp公式のAPTリポジトリを登録してインストールします。以下のコマンドを上から順にコピー＆ペーストして実行してください。

```bash
sudo apt-get update && sudo apt-get install -y gnupg software-properties-common wget

wget -O- https://apt.releases.hashicorp.com/gpg |   gpg --dearmor |   sudo tee /usr/share/keyrings/hashicorp-archive-keyring.gpg > /dev/null

echo "deb [signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(lsb_release -cs) main" |   sudo tee /etc/apt/sources.list.d/hashicorp.list

sudo apt-get update && sudo apt-get install -y terraform
```

### 🍎 Mac の方（Homebrew）
ターミナルで以下の2行を実行します。

```bash
brew tap hashicorp/tap
brew install hashicorp/tap/terraform
```
（※Homebrewが入っていない場合は、[Terraform公式ダウンロードページ](https://developer.hashicorp.com/terraform/install) からmacOS用のZIPをダウンロードし、解凍した `terraform` ファイルを `/usr/local/bin/` に置くだけでも動きます。）

---

## Step 2：Terraform の動作確認

ターミナルで以下を実行し、`Terraform v1.x.x` とバージョンが表示されればインストール成功です！

```bash
terraform -version
```

---

## Step 3：VS Code に「HashiCorp Terraform」拡張機能を入れる

1. VS Code左側の拡張機能アイコン（四角が4つ並んだマーク）をクリックします。
2. 検索欄に **`HashiCorp Terraform`** と入力し、HashiCorp公式の拡張機能をインストールします。
3. これを入れておくと、`.tf` ファイルが色分けされて見やすくなり、入力補完や文法エラーの赤波線が表示されるようになります！

---

## 🎉 準備完了チェック！

ターミナルで `vol2-datadog-iac` フォルダに移動し、以下の3つが動くことを確認しましょう。

```bash
cd vol2-datadog-iac
git --version
python3 --version
terraform -version
```

バッチリ動いたら、`[03_hands-on/01_terraform_hello_world.md](../03_hands-on/01_terraform_hello_world.md)` を開いて初めてのTerraformを実行してみましょう！
