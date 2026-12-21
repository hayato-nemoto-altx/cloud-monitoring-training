#!/usr/bin/env python3
"""SnowSQL 未導入・オフライン環境向け：内蔵SQLite模擬Snowflake DWHに対して -q / -f / -D 変数置換でSQLを実行するツール"""
import argparse
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _mock_snowflake_db import create_mock_connection, normalize_snowflake_sql


def substitute_vars(sql: str, var_pairs: list[str]) -> str:
    variables = {}
    for pair in var_pairs or []:
        if "=" not in pair:
            raise SystemExit(f"❌ -D オプションは KEY=VALUE 形式で指定してください: {pair}")
        k, v = pair.split("=", 1)
        variables[k.strip()] = v.strip()

    def repl(m):
        name = m.group(1)
        if name not in variables:
            raise SystemExit(f"❌ SQL内の変数 '&{name}' が未定義です。`-D {name}=値` を指定してください。")
        return variables[name]

    return re.sub(r"&([A-Za-z_][A-Za-z0-9_]*)", repl, sql)


def format_ascii_table(headers: list[str], rows: list[tuple]) -> str:
    str_rows = [[("NULL" if v is None else str(v)) for v in r] for r in rows]
    widths = [len(h) for h in headers]
    for sr in str_rows:
        for i, cell in enumerate(sr):
            widths[i] = max(widths[i], len(cell))

    sep = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
    hdr = "|" + "|".join(f" {h.ljust(widths[i])} " for i, h in enumerate(headers)) + "|"
    lines = [sep, hdr, sep]
    for sr in str_rows:
        lines.append("|" + "|".join(f" {cell.ljust(widths[i])} " for i, cell in enumerate(sr)) + "|")
    lines.append(sep)
    lines.append(f"{len(str_rows)} Row(s) produced.")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="オフライン用 擬似 SnowSQL クエリ実行ツール")
    parser.add_argument("-q", "--query", help="直接実行する SQL 文字列")
    parser.add_argument("-f", "--filename", help="実行する .sql ファイルパス")
    parser.add_argument("-D", "--variable", action="append", default=[], help="変数置換（例: -D target_schema=OPS）")
    parser.add_argument("-o", "--option", action="append", default=[], help="SnowSQL互換オプション（互換受入用）")
    args = parser.parse_args()

    if not args.query and not args.filename:
        raise SystemExit("❌ `-q \"SELECT ...\"` または `-f ファイル.sql` のいずれかを指定してください。")

    raw_sql = args.query if args.query else Path(args.filename).read_text(encoding="utf-8")
    substituted = substitute_vars(raw_sql, args.variable)
    clean_sql = normalize_snowflake_sql(substituted)

    conn = create_mock_connection()
    try:
        cur = conn.execute(clean_sql)
        headers = [desc[0].upper() for desc in (cur.description or [])]
        rows = cur.fetchall()
    except Exception as e:
        raise SystemExit(f"❌ SQL実行エラー: {e}\n--- 実行SQL ---\n{clean_sql}")
    finally:
        conn.close()

    print("* SnowSQL Offline Simulator (Connected to NOVAMART_DWH as DD_MONITOR_USER / DD_MONITOR_ROLE)")
    if headers:
        print(format_ascii_table(headers, rows))
    else:
        print("Statement executed successfully.")


if __name__ == "__main__":
    main()
