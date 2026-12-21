# 第7コマ：Providerメジャー更新（v3→v4廃止属性の修正）と異常時の切り戻し判断（約35分）

実務で長く運用されているTerraformリポジトリを引き継ぐと、**「Terraform Providerのメジャーバージョン（例：Datadog Provider v3 ➔ v4）を上げたら、古い書き方が廃止されていてエラーで動かなくなった！」** という保守タスクや、**「リリース直後に設定ミスに気づいたので即座に切り戻したい（ロールバック）」** という場面に出会います。

第7コマでは、あえて3つのバグが仕込まれたレガシーコードを最新のProvider v4準拠へ改修する手順と、Gitを使った安全なロールバック手順を両方マスターします！

---

## 前半：Provider v3 時代のレガシーコードを v4 準拠に改修する

### Step 1. 問題のあるレガシーファイルをコピーして診断する
作業ブランチを切り、`05_playground/legacy_v3_sample/legacy_monitors.tf` を `terraform_ops/monitors_order.tf` として取り込みます。

```bash
git checkout main
git pull origin main
git checkout -b feature/vol3-v4-migration
cp 05_playground/legacy_v3_sample/legacy_monitors.tf terraform_ops/monitors_order.tf
```

さっそく静的リンター（および `terraform validate`）にかけて、何が壊れているか診断しましょう！

```bash
python3 05_playground/scripts/inspect_hcl_and_security.py --dir terraform_ops
```

### 検出された 3 つのエラーを確認！
```text
❌ 3 件の修正ポイントが見つかりました:
  ・[monitors_order.tf:12行目] 未エスケープの Grok 記法 `%{word:level}` があります！Terraformでは `file()` で別ファイルから読むか `%%{...}` にエスケープしてください。
  ・[monitors_order.tf] datadog_monitor.order_legacy_monitor: `locked` 属性は Datadog Provider v4 で廃止されました（削除してください）
  ・[monitors_order.tf] datadog_monitor.order_legacy_monitor: query末尾の閾値 (3) と monitor_thresholds.critical (5) が不一致です！
```

どれも実際のProvider v4移行やモニター改修で頻出するリアルなエラーばかりです！

### Step 2. 3箇所すべてをクリーンに修正する
VS Codeで `terraform_ops/monitors_order.tf` を開き、以下の3点を修正して保存します。
1. **廃止属性 `locked = true` の行を削除**（Provider v4では `locked` は完全削除されました）。
2. **`message` 内の `%{word:level}` を `%%{word:level}` に変更**（または該当メモ行を削除）。
3. **閾値の不一致を解消**：`query` 末尾の `>= 3` と `monitor_thresholds` の `critical = 5` を、どちらも **`3`**（またはどちらも `${var.alert_threshold}`）に統一します。

保存したら再度チェックを走らせます！
```bash
cd terraform_ops
terraform fmt
terraform validate
cd ..
python3 05_playground/scripts/inspect_hcl_and_security.py --dir terraform_ops
```
`🎉 すべての静的チェックをパスしました！` と表示されたらコミット＆プッシュしてPRを `main` にマージし、手元の `main` もPullしておきましょう。

```bash
git add terraform_ops/monitors_order.tf
git commit -m "Vol.3 第7コマ：order-apiモニターをProvider v4スキーマへ移行し閾値不整合を修正"
git push -u origin feature/vol3-v4-migration
```
（※GitHubでPRマージ後、`git checkout main && git pull origin main` を実行！）

---

## 後半：リリース異常時の「立ち止まり」と `git revert` 切り戻し訓練

もし商用リリースで変更をマージ＆適用した直後に「しまった、条件式を間違えて本番で誤報が鳴り出してしまった！」と気づいたとき、焦って手作業でファイルをいじり回すと二次災害（新たな構文ミス）を招きます。
最も安全で確実な切り戻し（ロールバック）は、**`git revert` で「直前のコミットを綺麗に打ち消す新しいコミット」を作り、それを `plan / apply` して元の正常状態に戻すこと** です。手元で練習してみましょう！

```bash
# 1. 切り戻し練習用ブランチを作る
git checkout -b fix/rollback-drill

# 2. もし直前のコミット（HEAD）を取り消すコミットを自動生成したい場合：
git revert HEAD --no-edit

# 3. 何が起きたか差分とログを見てみよう！
git log -n 2 --oneline
git show HEAD --stat
```

`git revert` を使うと、「間違えたコミットの歴史」を隠蔽せずに残したまま、ファイルの中身だけを1つ前の安全な状態へ1秒で正確に戻せます！（※今回は練習なので、`main` にはマージせず以下のコマンドで練習ブランチだけ破棄して最新の `main` に戻っておきましょう。）

```bash
git checkout main
git branch -D fix/rollback-drill
```

---

## 🌟 チャレンジ課題

もし商用リリース当日に `terraform apply` を打った瞬間、Datadog API側の一時的なシステム障害（HTTP 500 / Timeout）で処理が途中で失敗したら、あなたはどう行動しますか？
「①焦って画面から手動でモニターを作り直す」「②一度状況を保全し、Datadog Status Page（`status.datadoghq.com`）で障害状況を確認のうえチームと相談して再作業枠を調整する」のどちらが安全か、理由とあわせて整理しておきましょう！（実務でもまさに②の冷静な再作業判断が事故を防ぎます。）

いよいよ次はVol.3の最終回、第8コマ（総仕上げミニ演習）です！
