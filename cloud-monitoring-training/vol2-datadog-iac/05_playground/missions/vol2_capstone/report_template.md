# Vol.2 総仕上げミニ演習 検証レポート

- **作成日**：2026/MM/DD
- **作成者**：（あなたの名前）

---

## 1. Log Pipeline ＆ Reference Table 構築結果

- **設定したパイプライン対象フィルタ**：（例：`source:(novamart-app OR novamart-legacy)`）
- **設定したプロセッサの順序と役割**：
  1. Grok Parser：
  2. Status / Service Remapper：
  3. Lookup Processor（Reference Table `novamart_error_catalog`）：

---

## 2. Multi Alert モニター発報確認＆JSON品質チェック結果

- `capstone_inventory` シナリオ送信時に Alert 発報したグループ（`service`, `host`）：
  - 1つ目：
  - 2つ目：
- `sanitize_and_validate_monitor.py` のチェック結果：
  - 全6項目クリア確認：（OK / 要修正）

---

## 3. 計画メンテナンス時の Downtime 安全設計チェック

「本番サーバー `prod-inv-02` 1台のみ、本日 14:00〜16:00 にOSパッチ適用メンテを行う」場合の Downtime 設定値：

- **対象モニター**：`novamart_prod_error_monitor`
- **指定すべき Group Scope（最重要）**：
- **終了時刻（End Time）の設定方針**：
- **もし Group Scope を空欄（All）にしてしまった場合に起きるリスク**：
