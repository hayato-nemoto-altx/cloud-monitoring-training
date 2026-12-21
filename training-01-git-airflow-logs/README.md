# 【Vol.1 基礎・ローカル基盤編】Git × AWSイベントログ × Airflow 実践演習

ようこそ！このリポジトリは、データ基盤・クラウド監視エンジニアとして現場に入る前に、**完全無料・0スタート**で基礎体力を身につける全4部作カリキュラムの **第1巻（Vol.1）** です。

---

## 📚 全4部作ロードマップと現在地

| 巻 | リポジトリテーマ | 主な習得スキル | 利用環境 |
| :--- | :--- | :--- | :--- |
| **👉 Vol.1（本作）** | **基礎・ローカル基盤編** | Git / PR運用、AWS JSONログ読解、Airflow（DAGとTask） | ローカルPC・GitHub・Docker（無料枠消費なし） |
| **Vol.2** | **IaC基礎＆Datadog監視編** | Terraform基礎、Datadogパイプライン・モニター・Downtime・未検知調査 | Terraform CLI ＋ Datadog 14日間無料トライアル |
| **Vol.3** | **Terraform×Datadog運用編** | 監視のコード化、PRデプロイ、ドリフト検知、HCLコンフリクト解消 | GitHub × Terraform × Datadog無料トライアル後半 |
| **Vol.4** | **データ基盤＆卒業総合演習編** | Snowflake監視・鮮度遅延、仕様逆提案・定量報告・商用手順書作成 | Snowflake 30日間無料トライアル ＋ 模擬チケット |

> [!IMPORTANT]
> **Vol.1ではまだ Datadog や Snowflake の無料トライアル登録は行いません！**
> 無料トライアルには日数制限（Datadogは14日間）があるため、Vol.1でGit操作やログ・Airflowの仕組みをじっくり固めてからVol.2でトライアルを開始します。焦らず安心して進めてください。

---

## ⏱️ 演習の進め方

- **1コマ 30〜40分程度 × 全8コマ** で、シフトや現業務のスキマ時間に自分のペースで進められます。
- Gitの操作は **「SourceTree（画面操作）」** と **「ターミナル（コマンド操作）」** の両方を併記しています。やりやすい方（余裕があれば両方！）で進めてください。
- `05_playground/` フォルダには、すぐに動かせる擬似AWSログ、調査スクリプト、ローカルAirflow環境がすべて同梱されています。

---

## 🗂️ 資料の目次

1. **[はじめに（目的・ゴール・管理者向けGitHub登録手順）](./00_intro/00_README.md)**
2. **座学編（まずは言葉のイメージを掴もう）**
   - [2-1. Git と GitHub の超ざっくり用語集](./01_lecture/01_git_github_basics.md)
   - [2-2. JSONログとAWSイベント（CloudWatch / Lambda）の読み方](./01_lecture/02_json_and_cloud_logs.md)
   - [2-3. Docker と Airflow（MWAA）の「DAG」と「Task」](./01_lecture/03_docker_and_airflow.md)
3. **[環境構築編（0から道具を揃えよう：Windows WSL2 / Mac 対応）](./02_setup/01_environment.md)**
4. **実践ハンズオン編（全8コマ）**
   - [第1コマ：GitHubリポジトリ作成と初めてのPull Request（約30分）](./03_hands-on/01_first_repo_and_branch.md)
   - [第2コマ：1人2役で「コンフリクト」を味わい、ファイル分割で防ぐ（約35分）](./03_hands-on/02_conflict_and_file_split.md)
   - [第3コマ：AWS（CloudWatch / Lambda）イベントJSONを解剖する（約35分）](./03_hands-on/03_read_aws_json_logs.md)
   - [第4コマ：なぜアラートが鳴らない？「属性欠落ログ」の差分調査（約35分）](./03_hands-on/04_missing_key_detective.md)
   - [第5コマ：DockerでローカルAirflowを起動し、DAGを動かしてみよう（約35分）](./03_hands-on/05_start_local_airflow.md)
   - [第6コマ：「DAGの失敗」と「Taskの失敗」の決定的な違いを体験する（約40分）](./03_hands-on/06_dag_vs_task_failure.md)
   - [第7コマ：擬似イベント生成ツールを改造して「テスト発報データ」を作る（約35分）](./03_hands-on/07_generate_custom_events.md)
   - [第8コマ：Vol.1 総仕上げミニ演習（模擬チケット調査＆PR提出）（約40分）](./03_hands-on/08_vol1_graduation_check.md)
5. **[Q&A・駆け込み寺（よくあるエラーと対処法）](./04_trouble/04_qa.md)**
6. **[ハンズオン資材置き場（05_playground の使い方）](./05_playground/README.md)**

困ったときは、まず `[04_trouble/04_qa.md](./04_trouble/04_qa.md)` を覗いてみてください。それでも解決しないときは、エラー画面のスクリーンショットを撮って気軽に先輩へ相談しましょう！
