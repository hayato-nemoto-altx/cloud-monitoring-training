# cloud-monitoring-training

クラウド・データ基盤の監視設計と IaC（Infrastructure as Code）によるチーム運用を、**完全無料・0スタート** で体系的に身につける実践ハンズオン教材（全4巻モノレポ）です。

これから監視・SRE・インフラ運用領域へ入る方の事前トレーニングとしてはもちろん、アプリケーション開発者や他領域エンジニアの方の自己研鑽としても、**メンターのレビュー待ちなしで最後まで自走・セルフチェック完結** できるように設計されています。

---

## 🎯 このリポジトリで身につく4つの実務力

1. **Git / GitHub による安全なチーム開発（セルフレビュー＆コンフリクト解消）**
   - ブランチ運用、Pull Request（PR）での差分セルフレビュー、コンフリクト（競合）の解消とファイル分割設計。
2. **誤報も検知漏れもないアラート・監視設計**
   - AWS（CloudWatch / Lambda / EC2）やアプリのJSONログ読解、環境分離・リトライ判定による「オオカミ少年アラート」の排除、ブラックリスト除外方式による「サイレント障害」の防止、初動を早める通知テンプレート設計。
3. **Datadog × Terraform による監視のコード化（IaC）**
   - ログパイプライン・CSVマスター連携（Reference Tables）・モニター・静観設定（Downtime）の構築と、Terraform（HCL）によるPRベースのデプロイ、GUI手動変更（ドリフト）の検知・解消。
4. **データ基盤（Airflow / Snowflake / SnowSQL）監視とカスタムメトリクス設計**
   - ワークフロー（DAG / Task）の異常検知、**SnowSQL** を用いた監視用SQLの試作とキーペア認証の基礎、**DatadogからSnowflakeへのカスタムクエリによるカスタムメトリクス（データ鮮度・滞留件数など）取得設計**、仕様整理および変更手順書の作成。

---

## 🗺️ 全4巻カリキュラム一覧（計31コマ）

各巻は **1コマ 30〜40分程度** に区切られており、業務のスキマ時間を使って自分のペースで進められます。すべての巻に自動検証スクリプトとオフライン用シミュレータが同梱されているため、社内ネットワーク制限や無料トライアル期限切れの環境でも最後まで完走可能です。

| 巻 / フォルダ | テーマ | コマ数・目安期間 | 利用環境（すべて無料・クレカ不要） | 状態 |
| :--- | :--- | :--- | :--- | :--- |
| **[Vol.1](./vol1-cloud-logs/README.md)**<br>`vol1-cloud-logs/` | **Git＆クラウドログ監視基礎編** | 全8コマ（約4.5〜5時間）<br>目安：1.5〜2週間 | VS Code / WSL2(Win) / Git / GitHub / Python 3<br>※無料トライアル消費なし | ✅ 収録済 |
| **[Vol.2](./vol2-datadog-iac/README.md)**<br>`vol2-datadog-iac/` | **IaC基礎＆Datadog実践監視編** | 全8コマ（約4.5〜5.5時間）<br>目安：2週間 | Terraform CLI ＋ Datadog公式無料ラボ<br>★中盤から **Datadog 14日間無料トライアル** 開始 | ✅ 収録済 |
| **[Vol.3](./vol3-terraform-ops/README.md)**<br>`vol3-terraform-ops/` | **Terraform×Datadogチーム運用編** | 全8コマ（約4.5〜5.5時間）<br>目安：1.5〜2週間 | GitHub × Terraform CLI<br>★**Datadog 14日間無料トライアル** 後半で連続実施 | ✅ 収録済 |
| **[Vol.4](./vol4-data-platform/README.md)**<br>`vol4-data-platform/` | **データ基盤監視＆総合演習編** | 全7コマ（約4.5〜5.5時間）<br>目安：1.5〜2週間 | Docker（ローカルAirflow）＋ **SnowSQL**<br>★**Snowflake 30日間無料トライアル** ＋ 総合演習 | ✅ 収録済 |

> [!WARNING]
> **無料トライアルは「使う巻に入る直前」まで登録しないでください！**
> Datadogの無料トライアルは開始から **14日間**、Snowflakeは **30日間** です。Vol.1の段階で登録してしまうと、実際に使う頃には期限が切れてしまいます。必ず `[docs/02_free_trial_strategy.md](./docs/02_free_trial_strategy.md)` のスケジュールガイドを確認してから進めてください。

---

## 🚀 はじめかた（受講クイックスタート）

1. **自分専用の練習用リポジトリを用意する**
   - このリポジトリの右上にある緑色の **`Use this template`** ➔ **`Create a new repository`** を押し、公開範囲を必ず **`Private`（非公開）** にして自分専用リポジトリ（例：`my-cloud-monitoring-training`）を作成します。
   - （※Templateボタンが表示されていない場合の手順は `[docs/03_monorepo_study_guide.md](./docs/03_monorepo_study_guide.md)` を参照してください。）
2. **キックオフ＆全体ガイドに目を通す（約10分）**
   - `[docs/00_kickoff_guide.md](./docs/00_kickoff_guide.md)`（★最初に必読：5つの鉄則・セルフチェック完結ルール・質問テンプレート）
   - `[docs/01_curriculum_roadmap.md](./docs/01_curriculum_roadmap.md)`（全体ロードマップ）
   - `[docs/02_free_trial_strategy.md](./docs/02_free_trial_strategy.md)`（無料トライアル開始タイミングの注意）
   - `[docs/03_monorepo_study_guide.md](./docs/03_monorepo_study_guide.md)`（モノレポでの `cd` 移動とセルフマージ運用のルール）
3. **Vol.1 からスタートし、セルフチェックで進めよう！**
   - `[vol1-cloud-logs/README.md](./vol1-cloud-logs/README.md)` を開き、環境構築編 ➔ 第1コマへと進みます。
   - コマンドを実行するときは、ターミナルで取り組む巻のフォルダ（例：`cd vol1-cloud-logs`）へ移動してから作業するのが基本ルールです。
   - 各コマや総仕上げ演習の Pull Request は、誰かのレビューを待つ必要はありません。同梱の検証スクリプトをパスさせ、GitHubの `Files changed` 画面で機密混入や意図しない差分がないことを **自分自身でセルフレビューして `main` へマージ** してください。

---

## 📂 リポジトリ構成

```text
cloud-monitoring-training/
├── README.md                         # このファイル（全体トップページ）
├── .gitignore                        # 全巻共通のGit除外設定（APIキー・秘密鍵・一時ファイルの誤Push防止）
├── docs/                             # 受講者向け共通ガイド
│   ├── 00_kickoff_guide.md           # 受講前オリエンテーション（5つの鉄則・セルフチェック手順・質問テンプレ）
│   ├── 01_curriculum_roadmap.md      # 全4巻の詳細カリキュラム・習得スキルマップ
│   ├── 02_free_trial_strategy.md     # 無料トライアル（Datadog / Snowflake）の期限管理ガイド
│   └── 03_monorepo_study_guide.md    # モノレポでの学習ルール・ブランチ命名・セルフレビュー手順
├── vol1-cloud-logs/                  # Vol.1：Git＆クラウドログ監視基礎編（全8コマ＋検証スクリプト）
├── vol2-datadog-iac/                 # Vol.2：IaC基礎＆Datadog実践監視編（全8コマ＋オフライン検証対応）
├── vol3-terraform-ops/               # Vol.3：Terraform×Datadogチーム運用編（全8コマ＋静的リンター・ドリフト検証）
└── vol4-data-platform/               # Vol.4：データ基盤監視＆総合演習編（全7コマ＋Airflow・SnowSQL・カスタムメトリクス）
```

---

## 📖 共通ガイド（`docs/`）

- **[00. 受講前キックオフガイド（5つの鉄則・セルフチェック完結ルール・質問テンプレ）](./docs/00_kickoff_guide.md)**
- **[01. カリキュラム全体ロードマップと到達スキル基準](./docs/01_curriculum_roadmap.md)**
- **[02. 完全無料で完走するためのトライアル計画ガイド](./docs/02_free_trial_strategy.md)**
- **[03. モノレポでの学習の進め方（ディレクトリ移動・Gitセルフレビュー運用）](./docs/03_monorepo_study_guide.md)**
