# 【Vol.1 Git＆クラウドログ監視基礎編】Git × AWSログ × アラート設計 実践演習

ようこそ！このフォルダ（`vol1-cloud-logs/`）は、`cloud-monitoring-training` 全4部作カリキュラムの **第1巻（Vol.1）** です（全体トップは `[../README.md](../README.md)`）。
これから監視・インフラ領域に携わる方の事前準備としてはもちろん、他領域エンジニアの方の自己研鑽としてもそのまま活用できる汎用的な実践教材になっています。

---

## 📚 全4部作ロードマップと現在地

| 巻 | リポジトリテーマ | 主な習得スキル | 利用環境 |
| :--- | :--- | :--- | :--- |
| **👉 Vol.1（本作）** | **Git＆クラウドログ監視基礎編** | Git / GitHubでのPR開発・コンフリクト解消、AWS JSONログ読解、誤報・検知漏れを防ぐ監視設計 | ローカルPC・GitHub・Python 3（Docker不要・無料枠消費なし） |
| **Vol.2** | **IaC基礎＆Datadog実践監視編** | Terraform基礎構文、Datadogログパイプライン・モニター構築・静観設定（Downtime） | Terraform CLI ＋ Datadog 14日間無料トライアル |
| **Vol.3** | **Terraform×Datadogチーム運用編** | 監視設定のコード化（IaC）、PRベースの変更反映、手動変更（ドリフト）検知、HCLコンフリクト解消 | GitHub × Terraform × Datadog無料トライアル後半 |
| **Vol.4** | **データ基盤監視＆総合演習編** | Airflowバッチ監視、Snowflakeデータ鮮度・ロード監視、要件整理・障害調査・手順書作成 | Docker（Airflow）＋ Snowflake 30日間無料トライアル |

> [!IMPORTANT]
> **Vol.1ではまだ Datadog や Snowflake の無料トライアル登録は行いません！**
> 無料トライアルには日数制限（Datadogは14日間）があるため、まずは日数制限のないVol.1でGit操作やログ読解・アラート設計の考え方をじっくり固めてからVol.2へ進みます。自分のペースで安心して取り組んでください。

---

## ⏱️ 演習の進め方

- **コマンドを実行する前のルール**：ターミナルで必ずこの巻のフォルダ（`cd vol1-cloud-logs`）に移動してから作業を進めてください。

- **1コマ 30〜40分程度 × 全8コマ** で区切られているため、日々のスキマ時間にコツコツ進められます。
- 架空のオンラインショップ **「NovaMart（ノヴァマート）」** のシステム運用チームを舞台に、リアルなログやメトリクスを動かしながら学びます。
- Gitの操作は **「SourceTree（画面操作）」** と **「ターミナル（コマンド操作）」** の両方を併記しています。やりやすい方を選んで進めてください。

---

## 🗂️ 資料の目次

1. **[はじめに（演習の目的・ゴール・GitHub登録手順）](./00_intro/00_README.md)**
2. **座学編（まずは言葉のイメージを掴もう）**
   - [2-1. Git と GitHub の超ざっくり用語集](./01_lecture/01_git_github_basics.md)
   - [2-2. JSONログとAWSイベント（CloudWatch / Lambda / EC2）の読み方](./01_lecture/02_json_and_aws_logs.md)
   - [2-3. 「良いアラート」と「オオカミ少年アラート」を分ける監視設計の基本](./01_lecture/03_alert_design_principles.md)
3. **[環境構築編（0から道具を揃えよう：Windows WSL2 / Mac 対応）](./02_setup/01_environment.md)**
4. **実践ハンズオン編（全8コマ）**
   - [第1コマ：GitHubリポジトリ作成と初めてのPull Request（約30分）](./03_hands-on/01_first_repo_and_pr.md)
   - [第2コマ：1人2役で「コンフリクト」を味わい、ファイル分割で防ぐ（約35分）](./03_hands-on/02_conflict_and_file_split.md)
   - [第3コマ：AWS（CloudWatch / Lambda / EC2）イベントJSONを解剖する（約30分）](./03_hands-on/03_read_aws_json_logs.md)
   - [第4コマ：誤報（オオカミ少年アラート）をなくせ！環境分離とリトライ判定（約35分）](./03_hands-on/04_reduce_alert_noise.md)
   - [第5コマ：検知漏れ（サイレント障害）を防げ！クエリ条件の落とし穴（約35分）](./03_hands-on/05_prevent_missed_alerts.md)
   - [第6コマ：Warning と Critical の閾値設計（メトリクス時系列とスパイク対策）（約35分）](./03_hands-on/06_metric_thresholds_and_severity.md)
   - [第7コマ：受け手が即動ける通知テンプレート設計とテストデータ検証（約35分）](./03_hands-on/07_actionable_notification_and_test.md)
   - [第8コマ：Vol.1 総仕上げミニ演習（新バッチ監視の設計・テスト・PR提出）（約40分）](./03_hands-on/08_vol1_capstone_mission.md)
5. **[Q&A・駆け込み寺（よくあるエラーと対処法）](./04_trouble/04_qa.md)**
6. **[ハンズオン資材置き場（05_playground の使い方）](./05_playground/README.md)**

困ったときは、まず `[04_trouble/04_qa.md](./04_trouble/04_qa.md)` を確認してみてください。それでも解決しない場合は、エラー画面のスクリーンショットを添えて気軽に周囲のメンバーやメンターへ相談しましょう！
