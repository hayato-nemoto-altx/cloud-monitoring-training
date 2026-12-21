# 模擬チケット①（Mission A）：新規連携先コンポーネントの監視追加依頼

- **起票元**：HAKURYUU アプリ開発担当
- **件名**：新規連携先 `coupon_delivery_worker` 追加に伴うアラート監視追加のお願い

## 依頼内容
来週のリリースで、新規連携先コンポーネント `coupon_delivery_worker` を追加します。
検証環境（`stg`）にて昨日テストエラーを発生させていますので、このコンポーネントが失敗した際にアラート検知できるよう、監視モニターの新規追加・商用リリースをお願いします。

---

## 参考：現在すでに商用稼働している既存モニターの定義
- **既存モニター名**：`【HAKURYUU(MWAA)】DAGの失敗を検知(DAG名:{{dag_id.name}}, task名:{{task_id.name}})`
- **既存モニターの監視条件**：
  - `source:amazon_mwaa`
  - `account_tag:hakuryuu`
  - `status:error`
  - `dag_id:delivery_system_integration`
  - `task_state:failed`
  （※`task_id` は特定の名前に絞らず、`delivery_system_integration` 配下の全Taskの `failed` を検知してタイトルに `task_id` を埋め込む仕様）

## あなたの調査ミッション
同フォルダの `mission_events.jsonl` を調査し、以下を明らかにしてください。
1. `coupon_delivery_worker` は「独立した新しいDAG」ですか？それとも「既存DAG配下のTask」ですか？
2. 検証環境（`stg`）で昨日何時何分にどのようなエラーとして記録されていますか？
3. 新規モニター開発・商用リリースは必要ですか？依頼元へどのようなコメントを返すべきか整理してください。
