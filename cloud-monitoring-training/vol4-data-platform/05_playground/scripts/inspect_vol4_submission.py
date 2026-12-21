#!/usr/bin/env python3
"""Vol.4 第6コマ・第7コマ（総合演習）用：Terraform HCL・監視SQL・custom_queries・Runbook・機密混入を一括セルフチェックするツール"""
import argparse
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _mock_snowflake_db import create_mock_connection, normalize_snowflake_sql
from validate_custom_queries import validate_config

CONFLICT_RE = re.compile(r"^(<{7}|={7}|>{7})", re.MULTILINE)
HARDCODED_KEY_RE = re.compile(r'\b(api_key|app_key|private_key|password)\s*=\s*"[A-Za-z0-9+/=_-]{12,}"', re.IGNORECASE)
PEM_HEADER_RE = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")
EMAIL_RE = re.compile(r"@[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")


def normalize_expr(val: str) -> str:
    v = val.strip().strip('"')
    if v.startswith("${") and v.endswith("}"):
        v = v[2:-1].strip()
    return v


def inspect_tf_dir(tf_dir: Path) -> tuple[list[str], set[str]]:
    issues = []
    monitor_names = set()
    if not tf_dir.exists():
        return [f"Terraform フォルダが見つかりません: {tf_dir}"], monitor_names

    for bad_ext in ("*.p8", "*.pem", "*.key", ".env"):
        for f in tf_dir.rglob(bad_ext):
            issues.append(f"[セキュリティ警告] {tf_dir} 内に機密ファイル `{f.name}` が置かれています！")

    tf_files = [f for f in sorted(list(tf_dir.rglob("*.tf")) + list(tf_dir.rglob("*.tfvars"))) if ".terraform" not in f.parts]
    if not tf_files:
        return [f"{tf_dir} 内に .tf ファイルが見つかりません。"], monitor_names

    for fp in tf_files:
        rel = fp.relative_to(tf_dir)
        raw = fp.read_text(encoding="utf-8")

        if CONFLICT_RE.search(raw):
            issues.append(f"[{rel}] コンフリクト記号が残っています。")
        if HARDCODED_KEY_RE.search(raw) or PEM_HEADER_RE.search(raw):
            issues.append(f"[{rel}] APIキーまたは秘密鍵のハードコードが疑われます！")
        emails = [e for e in EMAIL_RE.findall(raw) if not e.endswith("@example.com")]
        if emails:
            issues.append(f"[{rel}] 生の個人メールアドレス {emails} が含まれています。")

        # Strip heredocs & strings for brace balance check
        lines_out = []
        in_hd = None
        for line in raw.splitlines():
            if in_hd:
                if line.strip() == in_hd:
                    in_hd = None
                continue
            m_hd = re.search(r"<<-?([A-Z0-9_]+)", line)
            if m_hd:
                lines_out.append(line[: m_hd.start()])
                in_hd = m_hd.group(1)
                continue
            no_str = re.sub(r'"(?:\\.|[^"\\])*"', '""', line)
            lines_out.append(re.sub(r"(#|//).*", "", no_str))
        if in_hd:
            issues.append(f"[{rel}] ヒアドキュメント ({in_hd}) が閉じられていません。")
        stripped = "\n".join(lines_out)
        if stripped.count("{") != stripped.count("}"):
            issues.append(f"[{rel}] 波括弧 {{}} の数が一致していません。")

        if fp.suffix == ".tf":
            pattern = re.compile(r'resource\s+"datadog_monitor"\s+"([^"]+)"\s*\{', re.MULTILINE)
            for m in pattern.finditer(raw):
                rname = m.group(1)
                monitor_names.add(rname)
                depth, pos, in_s, esc = 1, m.end(), False, False
                while pos < len(raw) and depth > 0:
                    ch = raw[pos]
                    if in_s:
                        if esc:
                            esc = False
                        elif ch == "\\":
                            esc = True
                        elif ch == '"':
                            in_s = False
                    else:
                        if ch == '"':
                            in_s = True
                        elif ch == "{":
                            depth += 1
                        elif ch == "}":
                            depth -= 1
                    pos += 1
                block = raw[m.start() : pos]

                if re.search(r"^\s*locked\s*=", block, re.MULTILINE):
                    issues.append(f"[{rel}] datadog_monitor.{rname}: Provider v4 で廃止された `locked` 属性が使われています。")

                q_m = re.search(r'query\s*=\s*"((?:\\.|[^"\\])*)"', block)
                c_m = re.search(r"monitor_thresholds\s*\{[^}]*?\bcritical\s*=\s*([^\s\n}]+)", block, re.DOTALL)
                if q_m and c_m:
                    tail_m = re.search(r"(?:>=|>|<=|<|==)\s*([0-9.]+|\$\{[^}]+\})\s*$", q_m.group(1))
                    if tail_m and normalize_expr(tail_m.group(1)) != normalize_expr(c_m.group(1)):
                        issues.append(
                            f"[{rel}] datadog_monitor.{rname}: query末尾の閾値 ({tail_m.group(1)}) と "
                            f"monitor_thresholds.critical ({c_m.group(1)}) が不一致です！"
                        )
                if "tags" not in block:
                    issues.append(f"[{rel}] datadog_monitor.{rname}: `tags` を設定してください。")

    return issues, monitor_names


def inspect_stockout_sql(sql_path: Path) -> list[str]:
    issues = []
    if not sql_path.exists():
        return [f"SQLファイルが見つかりません: {sql_path}"]
    raw = sql_path.read_text(encoding="utf-8")
    if PEM_HEADER_RE.search(raw):
        issues.append(f"[{sql_path.name}] 秘密鍵文字列が含まれています！")
    if re.search(r"\bSELECT\s+\*", raw, re.IGNORECASE):
        issues.append(f"[{sql_path.name}] `SELECT *` は使用せず3列を明記してください。")

    conn = create_mock_connection()
    try:
        cur = conn.execute(normalize_snowflake_sql(raw))
        cols = [d[0].upper() for d in (cur.description or [])]
        rows = cur.fetchall()
    except Exception as e:
        conn.close()
        return [f"[{sql_path.name}] SQL実行エラー: {e}"]
    conn.close()

    if len(cols) != 3:
        issues.append(f"[{sql_path.name}] 返却カラム数は 3列 (WAREHOUSE_CODE, CATEGORY, STOCKOUT_ITEM_COUNT) にしてください（現在: {cols}）。")
    elif rows:
        for r in rows:
            if not isinstance(r[0], str) or not isinstance(r[1], str) or not isinstance(r[2], (int, float)):
                issues.append(f"[{sql_path.name}] カラム型が (文字列, 文字列, 数値) になっていません: {r}")
                break
    return issues


def inspect_runbook(rb_path: Path) -> list[str]:
    issues = []
    if not rb_path.exists():
        return [f"手順書(Runbook)ファイルが見つかりません: {rb_path}"]
    txt = rb_path.read_text(encoding="utf-8")
    if PEM_HEADER_RE.search(txt):
        issues.append(f"[{rb_path.name}] 秘密鍵文字列が含まれています！")
    if "TODO:" in txt or "TODO：" in txt:
        issues.append(f"[{rb_path.name}] 未記入の `TODO:` が残っています。すべてのセクションを自分の言葉で記入してください。")

    required_sections = ["## 1.", "## 2.", "## 3.", "## 4.", "## 5."]
    for sec in required_sections:
        if sec not in txt:
            issues.append(f"[{rb_path.name}] 必須セクション `{sec}` が見当たりません。")

    if not any(w in txt.lower() for w in ["revert", "切り戻し", "ロールバック", "無効化"]):
        issues.append(f"[{rb_path.name}] 異常時の切り戻し（ロールバック／無効化）に関する具体記載が見当たりません。")
    if "main" not in txt:
        issues.append(f"[{rb_path.name}] 事後処理における `main` ブランチへのマージ・同期記載が見当たりません。")

    return issues


def main():
    parser = argparse.ArgumentParser(description="Vol.4 提出物セルフチェッカー")
    parser.add_argument("--tf-dir", required=True, help="Terraform フォルダパス（例: terraform_dwh）")
    parser.add_argument("--sql", help="総合演習で作成した監視SQLパス")
    parser.add_argument("--custom-queries", help="総合演習で更新した custom_queries YAML パス")
    parser.add_argument("--runbook", help="総合演習で作成したリリース手順書(Runbook)パス")
    args = parser.parse_args()

    all_issues = []

    # 1. Terraform HCL check
    tf_issues, mon_names = inspect_tf_dir(Path(args.tf_dir))
    all_issues.extend(tf_issues)

    is_capstone = bool(args.sql or args.custom_queries or args.runbook)

    if not is_capstone:
        if all_issues:
            print("❌ Terraform HCL 検査で修正ポイントが見つかりました:")
            for i in all_issues:
                print(f"  ・{i}")
            raise SystemExit(1)
        print(f"✅ Terraform HCL 検査クリア (検出モニター: {sorted(mon_names)})")
        return

    # Capstone full check (all 4 artifacts)
    if "warehouse_stockout_alert" not in mon_names:
        all_issues.append(f"[{args.tf_dir}] リソース `datadog_monitor.warehouse_stockout_alert` が見つかりません（monitors_stockout.tf を確認してください）。")

    if args.sql:
        all_issues.extend(inspect_stockout_sql(Path(args.sql)))
    else:
        all_issues.append("--sql オプションで監視SQLファイルを指定してください。")

    if args.custom_queries:
        cq_issues, metrics = validate_config(Path(args.custom_queries), verbose=False)
        all_issues.extend(cq_issues)
        metric_names = {m["metric"] for m in metrics}
        if "snowflake.novamart.inventory.stockout_items" not in metric_names:
            all_issues.append(
                f"[{args.custom_queries}] カスタムメトリクス `snowflake.novamart.inventory.stockout_items` が生成されていません。"
            )
    else:
        all_issues.append("--custom-queries オプションで YAML ファイルを指定してください。")

    if args.runbook:
        all_issues.extend(inspect_runbook(Path(args.runbook)))
    else:
        all_issues.append("--runbook オプションで手順書ファイルを指定してください。")

    print("=== Vol.4 総合演習 セルフチェック結果 ===")
    if all_issues:
        print(f"\n❌ {len(all_issues)} 件の修正ポイントが見つかりました:")
        for iss in all_issues:
            print(f"  ・{iss}")
        raise SystemExit(1)

    print("  ✅ [1/4] SnowSQL 監視クエリ実行・3カラム構造・NULL対策 OK")
    print("  ✅ [2/4] Datadog custom_queries マッピング＆コスト安全性 (`snowflake.novamart.inventory.stockout_items`) OK")
    print("  ✅ [3/4] Terraform HCL (`warehouse_stockout_alert`) 構文・閾値整合・機密ゼロ OK")
    print("  ✅ [4/4] 本番リリース手順書 (Runbook) 全5セクション・切り戻し計画・事後mainマージ記載 OK")
    print("\n🎉 Vol.4 総合演習の全検査項目をクリアしました！安心して Pull Request を作成しセルフマージしてください！")


if __name__ == "__main__":
    main()
