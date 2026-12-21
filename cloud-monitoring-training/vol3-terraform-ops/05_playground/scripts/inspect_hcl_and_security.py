#!/usr/bin/env python3
"""Terraform(.tf / .tfvars) のセキュリティ・Provider v4非推奨属性・閾値整合・構文バランスを検査する静的リンター"""
import argparse
import re
from pathlib import Path

CONFLICT_RE = re.compile(r"^(<{7}|={7}|>{7})", re.MULTILINE)
HARDCODED_KEY_RE = re.compile(r'\b(api_key|app_key)\s*=\s*"[A-Za-z0-9]{16,}"')
HEX_SECRET_RE = re.compile(r'"[a-f0-9]{32,40}"')
EMAIL_RE = re.compile(r"@[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")
UNESCAPED_GROK_RE = re.compile(r"(?<!%)%\{[a-zA-Z0-9_.:'\")(-]+\}")
V3_REMOVED_RESOURCES = ['datadog_integration_aws"', 'datadog_integration_aws_tag_filter"', 'datadog_integration_aws_lambda_arn"']


def strip_comments_and_heredocs_for_braces(text: str) -> tuple[str, list[str]]:
    errors = []
    lines = text.splitlines()
    out_lines = []
    in_heredoc = None

    for line in lines:
        if in_heredoc is not None:
            if line.strip() == in_heredoc:
                in_heredoc = None
            continue
        m_hd = re.search(r"<<-?([A-Z0-9_]+)", line)
        if m_hd:
            out_lines.append(line[: m_hd.start()])
            in_heredoc = m_hd.group(1)
            continue
        no_str = re.sub(r'"(?:\\.|[^"\\])*"', '""', line)
        no_cmt = re.sub(r"(#|//).*", "", no_str)
        out_lines.append(no_cmt)

    if in_heredoc is not None:
        errors.append(f"ヒアドキュメント (<<-{in_heredoc}) の終了タグ '{in_heredoc}' が見つかりません")

    return "\n".join(out_lines), errors


def normalize_expr(val: str) -> str:
    v = val.strip().strip('"')
    if v.startswith("${") and v.endswith("}"):
        v = v[2:-1].strip()
    return v


def check_monitor_blocks(text: str, fname: str) -> list[str]:
    issues = []
    pattern = re.compile(r'resource\s+"datadog_monitor"\s+"([^"]+)"\s*\{', re.MULTILINE)
    for m in pattern.finditer(text):
        rname = m.group(1)
        depth = 1
        pos = m.end()
        in_str = False
        esc = False
        while pos < len(text) and depth > 0:
            ch = text[pos]
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
            else:
                if ch == '"':
                    in_str = True
                elif ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
            pos += 1
        block = text[m.start() : pos]

        if re.search(r"^\s*locked\s*=", block, re.MULTILINE):
            issues.append(f"[{fname}] datadog_monitor.{rname}: `locked` 属性は Datadog Provider v4 で廃止されました（削除してください）")

        q_match = re.search(r'query\s*=\s*"((?:\\.|[^"\\])*)"', block)
        c_match = re.search(r"monitor_thresholds\s*\{[^}]*?\bcritical\s*=\s*([^\s\n}]+)", block, re.DOTALL)
        if q_match and c_match:
            q_str = q_match.group(1)
            crit_norm = normalize_expr(c_match.group(1))
            tail_m = re.search(r"(?:>=|>|<=|<|==)\s*([0-9.]+|\$\{[^}]+\})\s*$", q_str)
            if tail_m:
                q_norm = normalize_expr(tail_m.group(1))
                if q_norm != crit_norm:
                    issues.append(
                        f"[{fname}] datadog_monitor.{rname}: query末尾の閾値 ({tail_m.group(1)}) と "
                        f"monitor_thresholds.critical ({c_match.group(1)}) が不一致です！"
                    )

        if "tags" not in block:
            issues.append(f"[{fname}] datadog_monitor.{rname}: `tags` が定義されていません（serviceやenvタグを付与しましょう）")

    return issues


def main():
    parser = argparse.ArgumentParser(description="Terraform(.tf / .tfvars) の静的構文＆セキュリティ検査を実行します")
    parser.add_argument("--dir", required=True, help="検査対象の Terraform フォルダパス")
    args = parser.parse_args()

    target_dir = Path(args.dir)
    if not target_dir.exists():
        raise SystemExit(f"❌ フォルダが見つかりません -> {target_dir}")

    tf_files = sorted(list(target_dir.rglob("*.tf")) + list(target_dir.rglob("*.tfvars")))
    tf_files = [f for f in tf_files if ".terraform" not in f.parts]

    if not tf_files:
        raise SystemExit(f"❌ {target_dir} 配下に .tf / .tfvars ファイルが見つかりません。")

    all_issues = []

    for env_f in target_dir.rglob(".env"):
        all_issues.append(f"[セキュリティ警告] Terraformフォルダ内に `.env` ({env_f.name}) が置かれています。親フォルダに置いて除外してください。")

    for fp in tf_files:
        rel = fp.relative_to(target_dir)
        raw = fp.read_text(encoding="utf-8")

        if CONFLICT_RE.search(raw):
            all_issues.append(f"[{rel}] Gitコンフリクト記号 (<<<<<<< / ======= / >>>>>>>) が残っています！")

        if HARDCODED_KEY_RE.search(raw) or HEX_SECRET_RE.search(raw):
            all_issues.append(f"[{rel}] 🚨 APIキーまたはシークレット文字列のハードコードが疑われます！環境変数を使用してください。")

        emails = [e for e in EMAIL_RE.findall(raw) if not e.endswith("@example.com")]
        if emails:
            all_issues.append(f"[{rel}] 生のメールアドレス {emails} が含まれています（ダミーまたはチャンネル通知変数に置換してください）。")

        if fp.suffix == ".tf":
            for lno, line in enumerate(raw.splitlines(), 1):
                if line.lstrip().startswith("#") or line.lstrip().startswith("//"):
                    continue
                for gm in UNESCAPED_GROK_RE.finditer(line):
                    token = gm.group(0)
                    if not token.startswith(("%{if", "%{for", "%{else", "%{endif", "%{endfor")):
                        all_issues.append(
                            f"[{rel}:{lno}行目] 未エスケープの Grok 記法 `{token}` があります！"
                            "Terraformでは `file()` で別ファイルから読むか `%%{...}` にエスケープしてください。"
                        )

            for old_res in V3_REMOVED_RESOURCES:
                if old_res in raw:
                    clean_res = old_res.rstrip('"')
                    all_issues.append(f"[{rel}] Provider v4 で削除された旧v3リソース `{clean_res}` が使われています。")

            all_issues.extend(check_monitor_blocks(raw, str(rel)))

        stripped, hd_errs = strip_comments_and_heredocs_for_braces(raw)
        for e in hd_errs:
            all_issues.append(f"[{rel}] {e}")
        for open_c, close_c, name in [("{", "}", "波括弧 {}"), ("[", "]", "角括弧 []"), ("(", ")", "丸括弧 ()")]:
            if stripped.count(open_c) != stripped.count(close_c):
                all_issues.append(
                    f"[{rel}] {name} の数が一致していません（開始 '{open_c}': {stripped.count(open_c)}個 / 終了 '{close_c}': {stripped.count(close_c)}個）"
                )

    print(f"=== Terraform HCL ＆ セキュリティ静的検査 ({target_dir}) ===")
    print(f"検査ファイル数: {len(tf_files)} ファイル")

    if all_issues:
        print(f"\n❌ {len(all_issues)} 件の修正ポイントが見つかりました:")
        for issue in all_issues:
            print(f"  ・{issue}")
        raise SystemExit(1)
    else:
        print("  ✅ シークレット・個人情報の混入なし")
        print("  ✅ コンフリクト記号・括弧バランス正常")
        print("  ✅ Datadog Provider v4 スキーマ・Grokエスケープ・閾値整合OK")
        print("\n🎉 すべての静的チェックをパスしました！")


if __name__ == "__main__":
    main()
