#!/usr/bin/env python3
"""ログ監視ルールJSONを評価し、正検知・誤報（ノイズ）・検知漏れを判定するシミュレータ"""
import argparse
import json
from pathlib import Path


def matches_rule(record: dict, rule: dict) -> bool:
    # 1. service 条件
    target_svc = rule.get("service", "*")
    if target_svc and target_svc != "*" and record.get("service") != target_svc:
        return False

    # 2. env 条件
    target_env = rule.get("env", "*")
    if target_env and target_env != "*" and record.get("env") != target_env:
        return False

    # 3. levels 条件
    target_levels = rule.get("levels", ["error"])
    if target_levels and record.get("level") not in target_levels:
        return False

    # 4. リトライ途中を除外するか (only_final_failure)
    if rule.get("only_final_failure", False):
        retry_info = record.get("retry")
        if isinstance(retry_info, dict) and retry_info.get("is_final_attempt") is False:
            return False

    # 5. include_error_codes (指定がある場合はそのエラーコードのみ許可)
    inc_codes = rule.get("include_error_codes") or []
    if len(inc_codes) > 0:
        if record.get("error_code") not in inc_codes:
            return False

    # 6. exclude_error_codes (既知のユーザー入力起因エラー等を除外)
    exc_codes = rule.get("exclude_error_codes") or []
    if len(exc_codes) > 0:
        if record.get("error_code") in exc_codes:
            return False

    return True


def main():
    parser = argparse.ArgumentParser(description="ログ監視ルールJSONの精度（誤報・検知漏れ）を検証します")
    parser.add_argument("--rule", required=True, help="監視ルールJSONファイルのパス")
    parser.add_argument("--logs", required=True, help="評価対象の .jsonl ログファイルのパス")
    args = parser.parse_args()

    rule_path = Path(args.rule)
    log_path = Path(args.logs)
    if not rule_path.exists():
        raise SystemExit(f"エラー: ルールファイルが見つかりません -> {rule_path}")
    if not log_path.exists():
        raise SystemExit(f"エラー: ログファイルが見つかりません -> {log_path}")

    try:
        rule = json.loads(rule_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise SystemExit(f"ルールJSONの構文エラー: {e}")

    records = [json.loads(line) for line in log_path.read_text(encoding="utf-8").splitlines() if line.strip()]

    true_positives = []
    false_positives = []
    false_negatives = []

    for r in records:
        fired = matches_rule(r, rule)
        should_fire = bool(r.get("expected_alert", False))
        if fired and should_fire:
            true_positives.append(r)
        elif fired and not should_fire:
            false_positives.append(r)
        elif (not fired) and should_fire:
            false_negatives.append(r)

    total_fired = len(true_positives) + len(false_positives)
    total_should = len(true_positives) + len(false_negatives)

    print(f"=== 監視ルール評価結果: {rule.get('monitor_name', rule_path.name)} ===")
    print(f"評価ログ総数 : {len(records)} 件（うち本来検知すべき本番障害: {total_should} 件）")
    print(f"アラート発報 : {total_fired} 件")
    print(f"  ✅ 正しく検知できた本番障害 : {len(true_positives)} / {total_should} 件")
    print(f"  ⚠️ 不要な誤報（ノイズ）     : {len(false_positives)} 件")
    print(f"  🚨 見逃した本番障害（漏れ） : {len(false_negatives)} 件")

    if false_positives:
        print("\n--- ⚠️ 誤報（ノイズ）の内訳：なぜ鳴らす必要がなかったか ---")
        for r in false_positives:
            print(f"  ・{r['timestamp']} | env={r.get('env')} | level={r.get('level')} | code={r.get('error_code')} | 理由: {r.get('category')}")

    if false_negatives:
        print("\n--- 🚨 見逃した本番障害（検知漏れ）の内訳 ---")
        for r in false_negatives:
            print(f"  ・{r['timestamp']} | source={r.get('source')} | code={r.get('error_code')} | 内容: {r.get('category')} ({r.get('message')})")

    if not false_positives and not false_negatives:
        print("\n🎉 パーフェクト！誤報ゼロ・検知漏れゼロの理想的な監視ルールです！")


if __name__ == "__main__":
    main()
