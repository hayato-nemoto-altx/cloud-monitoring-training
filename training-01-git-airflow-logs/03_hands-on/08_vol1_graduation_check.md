# 第8コマ：Vol.1 総仕上げミニ演習（模擬チケット調査＆PR提出）（約40分）

ここまで7コマの完走、本当にお疲れ様でした！
最終コマでは、これまでの知識をすべて組み合わせて、**現場で実際に飛び交う2件の模擬チケット（Mission A / Mission B）** を自力で調査し、調査・提案レポートを **Pull Request（PR）** として提出します。

これが自力でクリアできれば、Vol.1の目標スキルは完璧に身についています！

---

## 📂 課題ファイルの場所

VS Codeで以下の3つのファイルを開いて内容を確認してください。

1. **模擬チケット①（Mission A）**：`05_playground/missions/vol1_mission/ticket_01_mwaa_request.md`
   - テーマ：HAKURYUU 新規連携コンポーネント `coupon_delivery_worker` の監視追加依頼に対するログ調査と「改修要否」の仕様逆提案
2. **模擬チケット②（Mission B）**：`05_playground/missions/vol1_mission/ticket_02_missing_alert.md`
   - テーマ：営業DX オープン分析環境CSV取り込みバッチの商用アラート未検知調査（原因・期間・件数内訳・Hubbleへの波及有無）
3. **調査対象のイベントログ**：`05_playground/missions/vol1_mission/mission_events.jsonl`

---

## Step 1. 提出用ブランチを作成し、レポートの雛形をコピーする

```bash
git checkout main
git pull origin main
git checkout -b feature/vol1-mission-report
mkdir -p reports
cp 05_playground/missions/vol1_mission/report_template.md reports/vol1_report.md
```

---

## Step 2. ツールを使って `mission_events.jsonl` を調査する

第3・4・6コマで使ったコマンドや、VS Codeでのログ直接確認を組み合わせて2つのチケットの謎を解きましょう！

### 💡 ヒントコマンド（自分でオプションを組み立ててみよう）
```bash
# Mission A のヒント：hakuryuu のログ明細を確認する
python3 05_playground/scripts/inspect_logs.py 05_playground/missions/vol1_mission/mission_events.jsonl --account hakuryuu --show-records

# Mission B のヒント：eigyo_dx 商用環境での監視クエリ未検知をシミュレートする
python3 05_playground/scripts/simulate_monitor.py 05_playground/missions/vol1_mission/mission_events.jsonl --account eigyo_dx --env prd --require-event-object "CsvImportBatch_*"

# Mission B の横展開チェック：hubble 商用環境への影響有無を確認する
python3 05_playground/scripts/simulate_monitor.py 05_playground/missions/vol1_mission/mission_events.jsonl --account hubble --env prd
```
（※`mission_events.jsonl` 自体をVS Codeで開いて、`dag_id` や `task_state`、`env` の違いを直接目で確認するのもとても大事です！）

---

## Step 3. `reports/vol1_report.md` を記入して PR を作成する

調査結果が分かったら、`reports/vol1_report.md` の空欄を埋めます。
特に以下3つのポイントが書けているか、提出前にセルフチェックしてみてください。

### ✅ 提出前セルフチェックリスト
- [ ] **Mission A**：`coupon_delivery_worker` が独立した新規DAGではなく、既存DAG `delivery_system_integration` 配下の `task_id` であることを特定できているか？
- [ ] **Mission A**：既存モニターの条件と照らし合わせ、「新規モニター開発・商用リリースは不要でそのまま検知可能である」と、検証環境での実際の検知時刻（`2026-12-16T12:43:20Z`）を添えて依頼元へ提案できているか？
- [ ] **Mission B**：未検知の原因（`event_object` キーの欠落）だけでなく、**商用環境（`prd`）での未検知件数（`stg` の1件を混ぜずに正確に集計！）** とアラーム別の内訳、さらに **Hubbleには未検知影響が出ていない理由（監視クエリに `@event_object` を使用していないため）** まで明記できているか？

書けたらコミット＆プッシュし、GitHub上で Pull Request を作成します！

```bash
git add reports/vol1_report.md
git commit -m "Vol.1 総仕上げミニ演習レポートの提出"
git push -u origin feature/vol1-mission-report
```

> [!TIP]
> **先輩にレビューをお願いする場合**は、マージせずにこのPRのURLをチャットで先輩に共有して見てもらいましょう！独学で進めている場合は、自分で `Files changed` をセルフレビューしてマージまで完了させてOKです。

---

## 🎓 Vol.1 修了！次巻（Vol.2）へ向けて

**全8コマの完走、おめでとうございます！！**
0からスタートして、以下の基礎体力がすでにあなたの手の中にあります。

- Git / GitHub でブランチを切り、コンフリクトを恐れずPRベースで変更管理ができる
- AWS やデータ基盤の JSON ログから、案件・環境・障害種別を正確に読み解ける
- アラート未検知が起きたとき、キー欠落などの差分を見抜いて影響件数と他案件波及を定量報告できる
- Airflow（MWAA）の「DAG」と「Task」の階層構造を理解し、無駄な開発を防ぐ仕様提案ができる

次の **『Vol.2：IaC基礎＆Datadog監視編』** では、いよいよ Terraform の基本構文を学んだあと、**Datadog 14日間無料トライアル** をオンにして、今回学んだログを本物のDatadogへ流し込み、パイプライン・モニター・Downtime（非監視）を構築していきます。次のステップも楽しみながら進めていきましょう！
