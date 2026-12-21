#!/usr/bin/env python3
"""時系列メトリクスに対して評価ウィンドウ（N分間平均）とWarning/Critical閾値の挙動を検証するツール"""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="メトリクス監視ルールJSONを時系列データでシミュレーションします")
    parser.add_argument("--rule", required=True, help="メトリクス監視ルールJSONのパス")
    parser.add_argument("--metrics", required=True, help="時系列メトリクス .jsonl のパス")
    args = parser.parse_args()

    rule = json.loads(Path(args.rule).read_text(encoding="utf-8"))
    points = [json.loads(line) for line in Path(args.metrics).read_text(encoding="utf-8").splitlines() if line.strip()]

    window = int(rule.get("window_minutes", 1))
    warn_th = float(rule.get("warning_threshold", 75.0))
    crit_th = float(rule.get("critical_threshold", 90.0))
    rec_margin = float(rule.get("recovery_margin", 5.0))

    if warn_th >= crit_th:
        raise SystemExit("エラー: warning_threshold は critical_threshold より小さい値にしてください")

    print(f"=== メトリクス監視シミュレーション: {rule.get('monitor_name')} ===")
    print(f"評価ウィンドウ: 直近 {window} 分間平均 | Warning >= {warn_th}% | Critical >= {crit_th}% (復旧マージン -{rec_margin}%)\n")

    state = "OK"
    transitions = []

    for idx, pt in enumerate(points):
        start_idx = max(0, idx - window + 1)
        window_vals = [p["value"] for p in points[start_idx : idx + 1]]
        avg_val = sum(window_vals) / len(window_vals)
        raw_val = pt["value"]
        ts = pt["timestamp"]

        prev_state = state
        if avg_val >= crit_th:
            state = "CRITICAL"
        elif state == "CRITICAL" and avg_val >= (crit_th - rec_margin):
            state = "CRITICAL"
        elif avg_val >= warn_th:
            state = "WARNING"
        elif state == "WARNING" and avg_val >= (warn_th - rec_margin):
            state = "WARNING"
        else:
            state = "OK"

        marker = ""
        if state != prev_state:
            marker = f"  <== 🔔 状態変化: {prev_state} -> {state}"
            transitions.append((ts, prev_state, state, raw_val, avg_val))

        print(f"  {ts} | 生値={raw_val:5.1f}% | {window}分平均={avg_val:5.1f}% | 状態={state:8s}{marker}")

    print("\n--- 📋 アラート通知イベント一覧 ---")
    for ts, prev_s, new_s, raw_v, avg_v in transitions:
        print(f"  ・{ts} : [{prev_s} -> {new_s}] (その時点の生値={raw_v:.1f}%, {window}分平均={avg_v:.1f}%)")


if __name__ == "__main__":
    main()
