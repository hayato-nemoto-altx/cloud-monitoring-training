# 第7コマ：擬似イベント生成ツールを改造して「テスト発報データ」を作る（約35分）

監視コードを書いたあと、いきなり商用環境（`prd`）へ入れることは絶対にありません。
現場の標準フローでは、検証環境（`stg`）へ先にデプロイし、**「テスト用の異常イベントを流して、意図した通りのタイトル・本文・通知先でアラートが鳴るか」** を検証試験（工程03）で確かめます。

第7コマでは、次巻（Vol.2：Datadog実機編）でもそのまま使うイベント生成スクリプト `generate_mock_events.py` を動かし、自分で新しい監視テストシナリオを追加してGitHubへPRマージする実践を行います！

---

## Step 1. 既存のテストイベント生成スクリプトを動かしてみる

まずはターミナルで、最初から用意されている3つのシナリオを実行してみましょう。

```bash
# シナリオ1：Hubble の MWAA CPU 80%超過イベント
python3 05_playground/scripts/generate_mock_events.py --scenario mwaa_cpu_high

# シナリオ2：HAKURYUU の MWAA Task失敗イベント
python3 05_playground/scripts/generate_mock_events.py --scenario mwaa_task_failed

# シナリオ3：営業DX の Tableau Bridge セッション数超過イベント（ファイルへ保存）
python3 05_playground/scripts/generate_mock_events.py --scenario bridge_session_high --output /tmp/test_bridge.json
cat /tmp/test_bridge.json
```

`--env` を指定しない限り、誤爆防止のためデフォルトで `"env": "stg"`（検証環境タグ）が付く安全設計になっています。

---

## Step 2. ブランチを切って「新しい監視テストシナリオ」を1つ追加する

あなたに次のタスクが割り当てられたとします。
> 💬 **タスク**：「Snowflakeのデータ鮮度（最終更新からの経過時間）が120分を超えたときに鳴らす監視を検証したいので、`generate_mock_events.py` に **`snowflake_freshness_delay`** シナリオを追加してPRを出してください！」

### ① `main` を最新にしてから作業ブランチを作る
```bash
git checkout main
git pull origin main
git checkout -b feature/add-freshness-scenario
```

### ② `05_playground/scripts/generate_mock_events.py` にシナリオを追記する
VS Codeで `05_playground/scripts/generate_mock_events.py` を開きます。
`SCENARIOS = { ... }` の辞書の中に、4つ目のシナリオ `"snowflake_freshness_delay"` を追加して保存します。

```python
    "snowflake_freshness_delay": {
        "source": "snowflake",
        "account_tag": "hubble",
        "status": "error",
        "event_object": "SnowflakeDataFreshnessDelay",
        "table_name": "MART.DAILY_ACTIVE_USERS",
        "delay_minutes": 145,
        "threshold_minutes": 120,
        "message": "[Test] Snowflake table freshness delay exceeded 120 minutes",
    },
```

### ③ 動かしてJSON構文が正しいかテストする
コードを書いたら、コミットする前に必ず自分の手で動かして確認します！

```bash
python3 05_playground/scripts/generate_mock_events.py --scenario snowflake_freshness_delay
```

エラーが出ずに `"event_object": "SnowflakeDataFreshnessDelay"` を含む綺麗なJSONが出力されれば大成功です！

---

## Step 3. PRを作成してセルフレビュー＆マージする

1. 変更差分を `git diff`（またはSourceTreeの差分画面）で確認し、意図しない箇所を消していないかチェックします。
   ```bash
   git diff
   ```
2. コミット＆プッシュします。
   ```bash
   git add 05_playground/scripts/generate_mock_events.py
   git commit -m "Snowflakeデータ鮮度遅延のテストイベント生成シナリオを追加"
   git push -u origin feature/add-freshness-scenario
   ```
3. GitHub上でPRを作成して **`Files changed`** を確認し、`main` へマージします。
4. 最後に忘れず手元の `main` を最新化しておきましょう！
   ```bash
   git checkout main
   git pull origin main
   ```

---

## 🌟 チャレンジ課題

実際の現場では「正常時のイベント（リカバリ確認用）」もテストで流すことがあります。
もし余裕があれば、`--status-override info` のようにコマンド引数で `"status"` を `"error"` から `"info"`（正常復旧）に切り替えられるオプションを `generate_mock_events.py` に追加する方法を考えてみてください！

さあ、次はいよいよVol.1の最終回、第8コマ（総仕上げミニ演習）です！
