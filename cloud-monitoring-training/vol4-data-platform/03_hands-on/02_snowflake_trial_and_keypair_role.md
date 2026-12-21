# 第2コマ：Snowflake 30日間無料トライアル開設・最小権限モニタリングロール・RSAキーペア認証（約40分）

第2コマからは、クラウドDWH **Snowflake** に入ります。
実務でDatadogからSnowflakeへ監視クエリを投げるとき、人間の管理者アカウントやパスワードをそのまま設定するのはご法度です。このコマでは **Snowflake 30日間無料トライアル（クレジットカード不要）** を立ち上げ、**OpenSSLによるRSAキーペア生成** と **クレジットを浪費しない監視専用ウェアハウス＆最小権限ロール** を構築します！

> [!TIP]
> **無料トライアルに登録せずオフラインで進める方へ**
> Step 2 の `openssl` による鍵ペア生成と `.gitignore` 保護確認だけは手元のターミナルでそのまま実際に体験できます！Snowflake Web画面の操作（Step 1・Step 3）はの流れを読み、`05_playground/sql/01_setup_monitoring_role.sql` のSQL構造を確認してから第3コマ（ローカルSQLite模擬DWH対応）へ進んでください。

---

## Step 1. ★Snowflake 30日間無料トライアルを開設する

1. [Snowflake 無料トライアル登録ページ](https://signup.snowflake.com/) をブラウザで開きます。
2. 氏名・メールアドレス・会社/組織名（個人学習の場合は `Personal-Training` 等）・国（Japan）を入力して進みます。
3. エディションとクラウドプロバイダーを選択します。
   - **Edition**：**`Standard`** または **`Enterprise`**（どちらでも無料クレジット枠内で同じように動きます）
   - **Cloud Provider**：**`AWS`** / リージョン：**`Asia Pacific (Tokyo)`** を選択
   - クレジットカード登録は不要です（期間終了やクレジット消化で勝手に自動課金されることはありません）。
4. 届いたアクティベーションメールのリンクを開き、管理者用のユーザー名とパスワードを設定して **Snowsight（SnowflakeのWeb管理画面）** にログインします。
5. 画面左下の自分のアカウントアイコンをクリック ➔ アカウント名の横にあるコピーアイコン（**`Copy account identifier`**）を押し、表示された **`<組織名>.<アカウント名>`** をハイフン繋ぎにした **`<ORGNAME>-<ACCOUNT_NAME>`**（例：`ABCDXYZ-AB12345`）をメモに控えておきます（第3コマのSnowSQL接続で使います！）。

---

## Step 2. OpenSSL で監視サービスアカウント用の RSA キーペアを生成する

ターミナルで `vol4-data-platform` 直下にいることを確認し、リポジトリの外側（ホームディレクトリ配下の `~/.snowsql/`）または除外設定済みの鍵置き場に **秘密鍵（`.p8`）** と **公開鍵（`.pub`）** を生成します。今回は紛失しにくい `~/.snowsql/` に作りましょう。

```bash
mkdir -p ~/.snowsql
chmod 700 ~/.snowsql

# 1. 暗号化なしPKCS#8形式のRSA秘密鍵（2048bit）を生成（自動化・Datadog連携用）
openssl genrsa 2048 | openssl pkcs8 -topk8 -inform PEM -out ~/.snowsql/novamart_dd_key.p8 -nocrypt
chmod 600 ~/.snowsql/novamart_dd_key.p8

# 2. ペアとなる公開鍵を生成
openssl rsa -in ~/.snowsql/novamart_dd_key.p8 -pubout -out ~/.snowsql/novamart_dd_key.pub
```

次に、Snowflakeへ登録するための「ヘッダー行（`-----BEGIN PUBLIC KEY-----` 等）と改行を取り除いた1行の公開鍵文字列」を表示させてコピーします。

```bash
grep -v "PUBLIC KEY" ~/.snowsql/novamart_dd_key.pub | tr -d '
'; echo ""
```
出力された `MIIBIjANBgkqhki...` で始まる長い1行の文字列をコピーしておきます。

> [!WARNING]
> **秘密鍵（`novamart_dd_key.p8`）はパスワードそのものです！**
> 公開鍵（`.pub`）はSnowflake側に登録しますが、秘密鍵（`.p8`）は絶対にチャットに貼ったりGitリポジトリ内へコピーしてPushしたりしないでください。

---

## Step 3. 監視専用ウェアハウス・サンプルDWH・最小権限ロールを一括構築する

VS Codeで **`05_playground/sql/01_setup_monitoring_role.sql`** を開いて中身を確認しましょう。このSQLには実務のベストプラクティスが4つ詰まっています。

1. **`MONITOR_XS_WH` の作成**：最小サイズ `XSMALL` かつ **`AUTO_SUSPEND = 60`（60秒アイドルで自動停止）・`AUTO_RESUME = TRUE`** でクレジット浪費を防止。
2. **`NOVAMART_DWH`（`RAW` / `MART` / `OPS` スキーマ）と検証データの投入**：売上マート、在庫スナップショット、注文取り込みキュー、バッチ実行ログを作成し、「わざと更新が止まっている古いテーブル」や「エラー滞留レコード」を仕込んであります。
3. **最小権限ロール `DD_MONITOR_ROLE` の作成**：データの書き換え（`INSERT` / `DROP` 等）は一切許可せず、`USAGE` と `SELECT` 権限のみを付与。
4. **サービスユーザー `DD_MONITOR_USER` への `RSA_PUBLIC_KEY` 登録**。

### Snowsight（Web画面）で実行する手順
1. Snowsight左メニューの **`Projects` ➔ `Worksheets`** ➔ 右上の **`+`（SQL Worksheet）** を開きます。
2. `05_playground/sql/01_setup_monitoring_role.sql` の全文をワークシートに貼り付けます。
3. ファイル末尾近くにある `RSA_PUBLIC_KEY = 'PASTE_YOUR_PUBLIC_KEY_HERE'` の `'...'` の中身を、**Step 2 でコピーした `MIIBIj...` の公開鍵文字列** に書き換えます。
4. ワークシート全体を選択（`Ctrl + A` / `Cmd + A`）して右上の再生ボタン **`▶ Run`** を押します！
5. 下部の結果欄に `DD_MONITOR_USER` の `RSA_PUBLIC_KEY_FP`（公開鍵フィンガープリント `SHA256:...`）が表示されればセットアップ完了です！
   - *(※注意：ワークシートに貼った公開鍵は自分のアカウントの固有値なので、`05_playground/sql/01_setup_monitoring_role.sql` 自体は `'PASTE_YOUR_PUBLIC_KEY_HERE'` のままにしておきましょう。)*

---

## Step 4. SnowSQL 用の接続環境変数 `.env` を準備する

次の第3コマからコマンド1発で接続できるよう、`vol4-data-platform/.env` を作っておきます。

```bash
cp 05_playground/.env.example .env
```

VS Codeで `vol4-data-platform/.env` を開き、Step 1 で控えたアカウント識別子などを記入して保存します。

```ini
SNOWFLAKE_ACCOUNT=あなたのORGNAME-ACCOUNTNAME
SNOWFLAKE_USER=DD_MONITOR_USER
SNOWFLAKE_ROLE=DD_MONITOR_ROLE
SNOWFLAKE_WAREHOUSE=MONITOR_XS_WH
SNOWFLAKE_DATABASE=NOVAMART_DWH
SNOWFLAKE_PRIVATE_KEY_PATH=~/.snowsql/novamart_dd_key.p8
```

最後に必ず `git status` を打ち、**`.env` がGitの追跡対象に含まれていないこと** を確認してください！

---

## 🌟 チャレンジ課題

なぜ監視用の `DD_MONITOR_USER` を、データ投入バッチが使うETL用のウェアハウス（例：`ETL_LARGE_WH`）に相乗りさせるのではなく、わざわざ監視専用の `MONITOR_XS_WH`（X-Small）に分けたのでしょうか？
「①コストの可視化（監視にいくらクレジットを使ったか分離できる）」「②重いETLバッチと監視クエリの資源競合（キュー待ちによる監視タイムアウト）を防ぐ」「③万が一監視クエリが暴走してもXSサイズなので課金ダメージが最小で済む」の3つのメリットを押さえておきましょう！

これで第2コマは完了です。次の第3コマでは、いよいよ **SnowSQL CLI** を使ってキーペア接続とSQLファイル実行を行います！
