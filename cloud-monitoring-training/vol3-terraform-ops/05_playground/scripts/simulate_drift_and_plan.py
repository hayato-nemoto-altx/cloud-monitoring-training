#!/usr/bin/env python3
"""オフライン・トライアル期限切れ対応：ローカルの .tf / .tfvars と擬似クラウド状態JSONを比較し plan / drift を再現するツール"""
import argparse
import json
import re
from pathlib import Path


def parse_simple_tfvars(tfvars_path: Path | None) -> dict:
    vals = {}
    if not tfvars_path or not tfvars_path.exists():
        return vals
    text = tfvars_path.read_text(encoding="utf-8")
    for m in re.finditer(r'^\s*([a-zA-Z0-9_]+)\s*=\s*("([^"]*)"|([0-9.]+)|true|false)\s*$', text, re.MULTILINE):
        key = m.group(1)
        if m.group(3) is not None:
            vals[key] = m.group(3)
        elif m.group(4) is not None:
            num_s = m.group(4)
            vals[key] = float(num_s) if "." in num_s else int(num_s)
        else:
            vals[key] = (m.group(2) == "true")
    return vals


def parse_variable_defaults(tf_dir: Path) -> dict:
    defaults = {}
    for fp in sorted(tf_dir.glob("*.tf")):
        text = fp.read_text(encoding="utf-8")
        pattern = re.compile(r'variable\s+"([^"]+)"\s*\{', re.MULTILINE)
        for m in pattern.finditer(text):
            vname = m.group(1)
            depth = 1
            pos = m.end()
            while pos < len(text) and depth > 0:
                if text[pos] == "{":
                    depth += 1
                elif text[pos] == "}":
                    depth -= 1
                pos += 1
            body = text[m.end() : pos - 1]
            dm = re.search(r'default\s*=\s*("([^"]*)"|([0-9.]+))', body)
            if dm:
                if dm.group(2) is not None:
                    defaults[vname] = dm.group(2)
                elif dm.group(3) is not None:
                    ns = dm.group(3)
                    defaults[vname] = float(ns) if "." in ns else int(ns)
    return defaults


def resolve_vars(s: str, ctx: dict) -> str:
    s_clean = s.strip()
    if s_clean.startswith("var.") and s_clean[4:] in ctx:
        return str(ctx[s_clean[4:]])

    def repl(m):
        expr = m.group(1).strip()
        if expr.startswith("var."):
            k = expr[4:]
            return str(ctx.get(k, m.group(0)))
        return m.group(0)

    return re.sub(r"\$\{([^}]+)\}", repl, s_clean)


def extract_desired_monitors(tf_dir: Path, ctx: dict) -> dict[str, dict]:
    monitors = {}
    for fp in sorted(tf_dir.glob("*.tf")):
        text = fp.read_text(encoding="utf-8")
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
            if re.search(r"^\s*for_each\s*=", block, re.MULTILINE):
                continue

            name_m = re.search(r'name\s*=\s*"((?:\\.|[^"\\])*)"', block)
            type_m = re.search(r'type\s*=\s*"((?:\\.|[^"\\])*)"', block)
            query_m = re.search(r'query\s*=\s*"((?:\\.|[^"\\])*)"', block)
            crit_m = re.search(r"monitor_thresholds\s*\{[^}]*?\bcritical\s*=\s*([^\s\n}]+)", block, re.DOTALL)
            warn_m = re.search(r"monitor_thresholds\s*\{[^}]*?\bwarning\s*=\s*([^\s\n}]+)", block, re.DOTALL)

            q_unescaped = query_m.group(1).replace('\\"', '"') if query_m else ""
            crit_raw = resolve_vars(crit_m.group(1).strip().strip('"'), ctx) if crit_m else ""
            warn_raw = resolve_vars(warn_m.group(1).strip().strip('"'), ctx) if warn_m else ""

            def to_num(v):
                try:
                    return int(v) if str(v).isdigit() else float(v)
                except Exception:
                    return v

            addr = f"datadog_monitor.{rname}"
            monitors[addr] = {
                "name": resolve_vars(name_m.group(1), ctx) if name_m else "",
                "type": resolve_vars(type_m.group(1), ctx) if type_m else "log alert",
                "query": resolve_vars(q_unescaped, ctx),
                "critical": to_num(crit_raw),
                "warning": to_num(warn_raw),
            }
    return monitors


def main():
    parser = argparse.ArgumentParser(description="オフライン用 Terraform Plan & ドリフト検知シミュレータ")
    parser.add_argument("--dir", required=True, help="Terraform コードのフォルダパス")
    parser.add_argument("--var-file", help="適用する .tfvars ファイルパス")
    parser.add_argument("--remote-state", required=True, help="比較対象の擬似クラウド状態JSONパス")
    parser.add_argument("--apply", action="store_true", help="差分を擬似クラウド状態JSONへ反映（上書き保存）する")
    args = parser.parse_args()

    tf_dir = Path(args.dir)
    state_path = Path(args.remote_state)

    ctx = parse_variable_defaults(tf_dir)
    if args.var_file:
        ctx.update(parse_simple_tfvars(Path(args.var_file)))

    desired = extract_desired_monitors(tf_dir, ctx)
    remote = {}
    if state_path.exists():
        remote = json.loads(state_path.read_text(encoding="utf-8")).get("resources", {})

    to_add, to_change, to_destroy = [], [], []

    for addr, d_attrs in sorted(desired.items()):
        if addr not in remote:
            to_add.append((addr, d_attrs))
        else:
            r_attrs = remote[addr]
            diffs = {}
            for k in ("name", "type", "query", "critical", "warning"):
                if k in r_attrs and d_attrs.get(k) != r_attrs.get(k):
                    diffs[k] = (r_attrs.get(k), d_attrs.get(k))
            if diffs:
                to_change.append((addr, diffs, r_attrs.get("_gui_modified_note")))

    for addr in sorted(remote.keys()):
        if addr not in desired:
            to_destroy.append((addr, remote[addr]))

    print("=== [Offline Simulator] Terraform Plan & Drift Check ===")
    print(f"対象コード   : {tf_dir} (var-file: {args.var_file or 'default'})")
    print(f"比較クラウド : {state_path}\n")

    if not to_add and not to_change and not to_destroy:
        print("No changes. Your infrastructure matches the configuration.")
        return

    for addr, attrs in to_add:
        print(f"  # {addr} will be created")
        print(f'  + resource "datadog_monitor" "{addr.split(".")[1]}" {{')
        for k, v in attrs.items():
            print(f"      + {k:10s} = {json.dumps(v, ensure_ascii=False)}")
        print("    }\n")

    for addr, diffs, note in to_change:
        if note:
            print(f"  # ⚠️ Note: Refresh detected remote GUI change -> {note}")
        print(f"  # {addr} will be updated in-place")
        print(f'  ~ resource "datadog_monitor" "{addr.split(".")[1]}" {{')
        for k, (old_v, new_v) in diffs.items():
            print(f"      ~ {k:10s} = {json.dumps(old_v, ensure_ascii=False)} -> {json.dumps(new_v, ensure_ascii=False)}")
        print("    }\n")

    for addr, attrs in to_destroy:
        print(f"  # {addr} will be destroyed")
        print(f'  - resource "datadog_monitor" "{addr.split(".")[1]}" {{')
        print(f'      - name = {json.dumps(attrs.get("name"), ensure_ascii=False)}')
        print("    }\n")

    print(f"Plan: {len(to_add)} to add, {len(to_change)} to change, {len(to_destroy)} to destroy.")

    if args.apply:
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_text(json.dumps({"resources": desired}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"\n✅ Apply complete! 擬似クラウド状態 ({state_path}) をコードの通りに更新しました。")


if __name__ == "__main__":
    main()
