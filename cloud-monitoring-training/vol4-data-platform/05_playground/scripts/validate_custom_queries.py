#!/usr/bin/env python3
"""Datadog Snowflake Integration の custom_queries YAML定義を解析し、模擬DWH上でSQL実行・型整合・コスト安全性を検査するツール"""
import argparse
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _mock_snowflake_db import create_mock_connection, normalize_snowflake_sql

HIGH_CARDINALITY_COLS = {"ORDER_ID", "USER_ID", "CUSTOMER_ID", "SKU_CODE", "RUN_ID", "REQUEST_ID", "SESSION_ID"}
VALID_COL_TYPES = {"tag", "gauge", "count", "rate", "monotonic_count"}


def parse_custom_queries_yaml(yaml_text: str) -> dict:
    """PyYAML があれば使用し、なければ標準ライブラリのみの専用インデントパーサーで custom_queries YAML を読み込む"""
    try:
        import yaml  # type: ignore
        loaded = yaml.safe_load(yaml_text)
        if isinstance(loaded, dict):
            return loaded
    except Exception:
        pass

    lines = yaml_text.splitlines()
    queries = []
    curr_q = None
    section = None
    curr_col = None
    query_indent = None
    query_lines = []

    def flush_query_block():
        nonlocal query_indent, query_lines
        if curr_q is not None and section == "query_block":
            curr_q["query"] = "\n".join(query_lines).strip()
            query_indent = None
            query_lines = []

    for raw_line in lines:
        if section == "query_block":
            stripped_check = raw_line.strip()
            indent = len(raw_line) - len(raw_line.lstrip(" "))
            if not stripped_check:
                query_lines.append("")
                continue
            if query_indent is None and indent > 4:
                query_indent = indent
            if query_indent is not None and indent >= query_indent:
                query_lines.append(raw_line[query_indent:])
                continue
            else:
                flush_query_block()
                section = None

        line_no_cmt = re.sub(r"\s+#.*$", "", raw_line) if not raw_line.lstrip().startswith("#") else ""
        s = line_no_cmt.strip()
        if not s or s == "custom_queries:":
            continue

        indent = len(line_no_cmt) - len(line_no_cmt.lstrip(" "))

        # Top-level list item under custom_queries (indent 2: "- metric_prefix: ...")
        if indent <= 3 and s.startswith("- "):
            curr_q = {"columns": [], "tags": []}
            queries.append(curr_q)
            section = None
            curr_col = None
            rest = s[2:].strip()
            if ":" in rest:
                k, v = rest.split(":", 1)
                curr_q[k.strip()] = v.strip().strip('"').strip("'")
            continue

        if curr_q is None:
            continue

        if indent == 4 and ":" in s and not s.startswith("- "):
            k, v = s.split(":", 1)
            k, v = k.strip(), v.strip()
            if k == "query" and v.startswith("|"):
                section = "query_block"
                query_indent = None
                query_lines = []
            elif k == "columns":
                section = "columns"
            elif k == "tags":
                section = "tags"
            else:
                section = None
                curr_q[k] = int(v) if v.isdigit() else v.strip('"').strip("'")
            continue

        if section == "columns":
            if s.startswith("- "):
                curr_col = {}
                curr_q["columns"].append(curr_col)
                rest = s[2:].strip()
                if ":" in rest:
                    k, v = rest.split(":", 1)
                    curr_col[k.strip()] = v.strip().strip('"').strip("'")
            elif curr_col is not None and ":" in s:
                k, v = s.split(":", 1)
                curr_col[k.strip()] = v.strip().strip('"').strip("'")
        elif section == "tags" and s.startswith("- "):
            curr_q["tags"].append(s[2:].strip().strip('"').strip("'"))

    flush_query_block()
    return {"custom_queries": queries}


def validate_config(config_path: Path, verbose: bool = True) -> tuple[list[str], list[dict]]:
    if not config_path.exists():
        return [f"設定ファイルが見つかりません: {config_path}"], []

    data = parse_custom_queries_yaml(config_path.read_text(encoding="utf-8"))
    cq_list = data.get("custom_queries")
    if not isinstance(cq_list, list) or len(cq_list) == 0:
        return ["`custom_queries:` リストが空、または形式が不正です。"], []

    issues = []
    emitted_metrics = []
    conn = create_mock_connection()

    for idx, entry in enumerate(cq_list, 1):
        prefix = str(entry.get("metric_prefix", "")).strip()
        interval = entry.get("collection_interval")
        sql_raw = str(entry.get("query", "")).strip()
        cols_cfg = entry.get("columns") or []
        static_tags = entry.get("tags") or []

        label = f"クエリ#{idx} (prefix={prefix or '未設定'})"

        if not prefix:
            issues.append(f"[{label}] `metric_prefix` が指定されていません。")

        # 1. Check collection_interval warehouse credit safety
        if not isinstance(interval, (int, float)):
            issues.append(f"[{label}] `collection_interval`（実行間隔・秒）を数値で指定してください（推奨: 900秒以上）。")
        elif interval < 300:
            issues.append(
                f"[{label}] `collection_interval: {interval}` 秒は短すぎます！"
                "Snowflakeウェアハウス(AUTO_SUSPEND=60)が自動停止できず24時間課金され続けるため、300秒以上（推奨: 900秒=15分）に設定してください。"
            )

        # 2. Check SELECT * prohibition
        if re.search(r"\bSELECT\s+\*", sql_raw, flags=re.IGNORECASE):
            issues.append(f"[{label}] `SELECT *` は列順が変わるとマッピングが壊れるため禁止です。列名を明記してください。")

        # 3. Execute SQL against mock Snowflake DB
        clean_sql = normalize_snowflake_sql(sql_raw)
        try:
            cur = conn.execute(clean_sql)
            sql_headers = [d[0].upper() for d in (cur.description or [])]
            rows = cur.fetchall()
        except Exception as e:
            issues.append(f"[{label}] SQL実行エラー: {e}")
            continue

        # 4. Check column count match
        if len(sql_headers) != len(cols_cfg):
            issues.append(
                f"[{label}] SELECTの返却カラム数 ({len(sql_headers)}列: {sql_headers}) と "
                f"YAMLの `columns` 定義数 ({len(cols_cfg)}個) が一致していません！"
            )

        # 5. Check column types & high cardinality
        compare_len = min(len(sql_headers), len(cols_cfg))
        has_metric_col = False
        for c_i in range(compare_len):
            sql_col_name = sql_headers[c_i]
            c_def = cols_cfg[c_i]
            c_name = str(c_def.get("name", "")).strip()
            c_type = str(c_def.get("type", "")).strip()

            if not c_name or c_type not in VALID_COL_TYPES:
                issues.append(f"[{label}] columns[{c_i+1}番目] の name/type が不正です: {c_def}")
                continue

            if c_type == "tag":
                if sql_col_name in HIGH_CARDINALITY_COLS or c_name.upper() in HIGH_CARDINALITY_COLS:
                    issues.append(
                        f"[{label}] 高カーディナリティ列 `{sql_col_name}` が `type: tag` に指定されています！"
                        "ユニーク数が無限に増えカスタムメトリクス課金が爆発するため GROUP BY で集約してください。"
                    )
            else:
                has_metric_col = True

            # Validate actual data types on returned rows
            for r_i, row in enumerate(rows, 1):
                val = row[c_i]
                if val is None:
                    issues.append(
                        f"[{label}] 実行結果{r_i}行目の `{sql_col_name}` が NULL です（COALESCE等で欠損対策を入れてください）。"
                    )
                    break
                if c_type in ("gauge", "count", "rate", "monotonic_count") and not isinstance(val, (int, float)):
                    issues.append(
                        f"[{label}] カラム順または型の不一致: SQLの{c_i+1}列目 `{sql_col_name}` の値は文字列 '{val}' ですが、"
                        f"columns[{c_i+1}番目] (`{c_name}`) が数値用の `type: {c_type}` になっています！"
                    )
                    break
                if c_type == "tag" and isinstance(val, (int, float)):
                    issues.append(
                        f"[{label}] カラム順または型の不一致: SQLの{c_i+1}列目 `{sql_col_name}` の値は数値 `{val}` ですが、"
                        f"columns[{c_i+1}番目] (`{c_name}`) が `type: tag` になっています！"
                    )
                    break

        if not has_metric_col:
            issues.append(f"[{label}] `type: gauge`（または `count`）の数値メトリクス列が1つも定義されていません。")

        # Build emitted custom metrics if this query has no errors
        if len(sql_headers) == len(cols_cfg):
            for row in rows:
                row_tags = list(static_tags)
                ok_row = True
                for c_i, c_def in enumerate(cols_cfg):
                    if c_def.get("type") == "tag":
                        row_tags.append(f"{c_def['name']}:{row[c_i]}")
                for c_i, c_def in enumerate(cols_cfg):
                    if c_def.get("type") in ("gauge", "count", "rate", "monotonic_count"):
                        val = row[c_i]
                        if isinstance(val, (int, float)):
                            emitted_metrics.append({
                                "metric": f"{prefix}.{c_def['name']}",
                                "type": c_def["type"],
                                "value": val,
                                "tags": row_tags,
                            })
                        else:
                            ok_row = False

    conn.close()

    if verbose:
        print(f"=== Datadog × Snowflake custom_queries 検証結果 ({config_path}) ===")
        print(f"定義クエリ数: {len(cq_list)} 本")
        if issues:
            print(f"\n❌ {len(issues)} 件の設計エラーが見つかりました:")
            for iss in issues:
                print(f"  ・{iss}")
        else:
            print("  ✅ ウェアハウス実行間隔（クレジット節約設定）OK")
            print("  ✅ SELECT カラム順と columns (tag / gauge) の型マッピング完全一致")
            print("  ✅ NULL対策およびカーディナリティ安全性 OK\n")
            print(f"--- 📊 生成される Datadog カスタムメトリクス一覧 (計 {len(emitted_metrics)} データポイント) ---")
            for m in emitted_metrics:
                print(f"  ・{m['metric']} ({m['type']}) = {m['value']}  | tags={m['tags']}")
            print("\n🎉 カスタムクエリ定義の検証をすべてパスしました！")

    return issues, emitted_metrics


def main():
    parser = argparse.ArgumentParser(description="Datadog Snowflake custom_queries YAML 定義を検証します")
    parser.add_argument("--config", required=True, help="検証対象の custom_queries YAML パス")
    args = parser.parse_args()

    issues, _ = validate_config(Path(args.config), verbose=True)
    if issues:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
