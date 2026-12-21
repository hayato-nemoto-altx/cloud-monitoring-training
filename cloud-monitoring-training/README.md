# cloud-monitoring-training

クラウド・データ基盤の監視設計と IaC（Infrastructure as Code）によるチーム運用を、**完全無料・0スタート** で体系的に身につける実践ハンズオン教材（全4巻モノレポ）です。

これから監視・SRE・インフラ運用領域へ入る方の事前トレーニングとしてはもちろん、アプリケーション開発者や他領域エンジニアの方の自己研鑽としてもそのまま活用できるように設計されています。

---

## 🎯 このリポジトリで身につく4つの実務力

1. **Git / GitHub による安全なチーム開発**
   - ブランチ運用、Pull Request（PR）でのセルフレビュー、コンフリクト（競合）の解消とファイル分割設計。
2. **誤報も検知漏れもないアラート・監視設計**
   - AWS（CloudWatch / Lambda / EC2）やアプリのJSONログ読解、環境分離・リトライ判定による「オオカミ少年アラート」の排除、ブラックリスト除外方式による「サイレント障害」の防止、初動を早める通知テンプレート設計。
3. **Datadog × Terraform による監視のコード化（IaC）**
   - ログパイプライン・モニター・静観設定（Downtime）の構築と、Terraform（HCL）によるPRベースのデプロイ、GUI手動変更（ドリフト）の検知・解消。
4. **データ基盤（Airflow / Snowflake）のパイプライン監視と運用ドキュメント作成**
   - ワークフロー（DAG / Task）の異常検知、DWHのデータ鮮度・ロード失敗監視、仕様提案や変更手順書の作成。

---

## 🗺️ 全4巻カリキュラム一覧（計31コマ目安）

各巻は **1コマ 30〜40分程度** に区切られており、業務のスキマ時間を使って自分のペースで進められます。

| 巻 / フォルダ | テーマ | コマ数・目安期間 | 利用環境（すべて無料・クレカ不要） | 状態 |
| :--- | :--- | :--- | :--- | :--- |
| **[Vol.1](./vol1-cloud-logs/README.md)**<br>`vol1-cloud-logs/` | **Git＆クラウドログ監視基礎編** | 全8コマ（約4.5〜5時間）<br>目安：1.5〜2週間 | VS Code / WSL2(Win) / Git / GitHub / Python 3<br>※無料トライアル消費なし | ✅ 収録済 |
| **[Vol.2](./vol2-datadog-iac/README.md)**<br>`vol2-datadog-iac/` | **IaC基礎＆Datadog実践監視編** | 全8コマ（約4.5〜5.5時間）<br>目安：2週間 | Terraform CLI ＋ Datadog公式無料ラボ<br>★中盤から **Datadog 14日間無料トライアル** 開始 | ✅ 収録済 |
| **[Vol.3](./vol3-terraform-ops/README.md)**<br>`vol3-terraform-ops/` | **Terraform×Datadogチーム運用編** | 全8コマ（約4.5〜5.5時間）<br>目安：1.5〜2週間 | GitHub × Terraform CLI<br>★**Datadog 14日間無料トライアル** 後半で連続実施 | ✅ 収録済 |
| **[Vol.4](./vol4-data-platform/README.md)**<br>`vol4-data-platform/` | **データ基盤監視＆総合演習編** | 全7コマ（約4.5〜5.5時間）<br>目安：1.5〜2週間 | Docker（ローカルAirflow）<br>★**Snowflake 30日間無料トライアル** ＋ 総合演習 | 🚧 順次追加 |

> [!WARNING]
> **無料トライアルは「使う巻に入る直前」まで登録しないでください！**
> Datadogの無料トライアルは開始から **14日間** です。Vol.1の段階で登録してしまうと、Vol.2・Vol.3に入る頃には期限が切れてしまいます。必ず `[docs/02_free_trial_strategy.md](./docs/02_free_trial_strategy.md)` のスケジュールガイドを確認してから進めてください。

---

## 🚀 はじめかた（受講者向けクイックスタート）

1. **自分専用の練習用リポジトリを用意する**
   - このリポジトリの右上にある緑色の **`Use this template`** ➔ **`Create a new repository`** を押し、公開範囲を **`Private`（非公開）** にして自分専用リポジトリ（例：`my-cloud-monitoring-training`）を作成します。
   - （※Templateボタンが表示されていない場合のクローン・複製手順は `[docs/03_monorepo_study_guide.md](./docs/03_monorepo_study_guide.md)` を参照してください。）
2. **キックオフ＆全体ガイドに目を通す（約10分）**
   - `[docs/00_kickoff_guide.md](./docs/00_kickoff_guide.md)`（★最初に必読：5つの鉄則＆質問・PRテンプレート）
   - `[docs/01_curriculum_roadmap.md](./docs/01_curriculum_roadmap.md)`（全体ロードマップ）
   - `[docs/02_free_trial_strategy.md](./docs/02_free_trial_strategy.md)`（無料トライアル開始タイミングの注意）
   - `[docs/03_monorepo_study_guide.md](./docs/03_monorepo_study_guide.md)`（モノレポでの `cd` 移動とブランチ運用のルール）
3. **Vol.1 からスタートする！**
   - `[vol1-cloud-logs/README.md](./vol1-cloud-logs/README.md)` を開き、環境構築編 ➔ 第1コマへと進みます。
   - コマンドを実行するときは、ターミナルで取り組む巻のフォルダ（例：`cd vol1-cloud-logs`）へ移動してから作業するのが基本ルールです。

---

## 📂 リポジトリ構成

```text
cloud-monitoring-training/
├── README.md                         # このファイル（全体トップページ）
├── .gitignore                        # 全巻共通のGit除外設定（APIキーや一時ファイルの誤Push防止）
├── docs/                             # 全体共通ドキュメント
│   ├── 00_kickoff_guide.md           # 受講前オリエンテーション＆18分説明録画台本
│   ├── 01_curriculum_roadmap.md      # 全4巻の詳細カリキュラム・習得スキルマップ
│   ├── 02_free_trial_strategy.md     # 無料トライアル（Datadog / Snowflake）の期限管理ガイド
│   ├── 03_monorepo_study_guide.md    # モノレポでの学習ルール・ブランチ命名・PR手順
│   └── 04_admin_and_mentor_guide.md  # 管理者・メンター向け運用ガイド（配布・新巻追加・レビュー基準）
├── vol1-cloud-logs/                  # Vol.1：Git＆クラウドログ監視基礎編（全8コマ＋検証スクリプト）
├── vol2-datadog-iac/                 # Vol.2：IaC基礎＆Datadog実践監視編
├── vol3-terraform-ops/               # Vol.3：Terraform×Datadogチーム運用編
└── vol4-data-platform/               # Vol.4：データ基盤監視＆総合演習編
```

---

## 📖 共通ドキュメント（`docs/`）

- **[00. 受講前キックオフガイド（5つの鉄則・質問テンプレ・説明録画台本）](./docs/00_kickoff_guide.md)**
- **[01. カリキュラム全体ロードマップと到達スキル基準](./docs/01_curriculum_roadmap.md)**
- **[02. 完全無料で完走するためのトライアル計画ガイド](./docs/02_free_trial_strategy.md)**
- **[03. モノレポでの学習の進め方（ディレクトリ移動・Git運用ルール）](./docs/03_monorepo_study_guide.md)**
- **[04. 管理者・メンター向け運用＆レビューガイド](./docs/04_admin_and_mentor_guide.md)**
