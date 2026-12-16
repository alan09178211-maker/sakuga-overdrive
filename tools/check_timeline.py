#!/usr/bin/env python3
"""Lightweight arithmetic/format check for a Sakuga Overdrive shot timeline.

This is an optional QA helper, not a prompt generator and not a hard dependency
of the skill.

Usage:
    python tools/check_timeline.py examples/space-base-25s.md --total 25 --shots 10
    python tools/check_timeline.py saved-output.md --total 30 --shots 8
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

SHOT_RE = re.compile(r"^镜头(\d+)\|(\d+)-(\d+)秒：(.*)$")


def check(text: str, total: int | None, shots: int | None) -> tuple[list[str], dict]:
    issues: list[str] = []
    found: list[tuple[int, int, int, str]] = []

    for line in text.splitlines():
        match = SHOT_RE.match(line.strip())
        if match:
            number, start, end, body = match.groups()
            found.append((int(number), int(start), int(end), body))

    if not found:
        issues.append("没有找到形如「镜头N|a-b秒：…」的镜头行。")
        return issues, {"count": 0}

    numbers = [item[0] for item in found]
    if numbers != list(range(1, len(found) + 1)):
        issues.append(f"镜头号不是从1起的连续序列：{numbers}")

    if found[0][1] != 0:
        issues.append(f"首镜不是从0秒开始，而是{found[0][1]}秒。")

    last_end = 0
    for index, (number, start, end, body) in enumerate(found):
        if start != last_end:
            issues.append(f"镜头{number}起点{start}秒与上一镜终点{last_end}秒不连续。")
        if end <= start:
            issues.append(f"镜头{number}的时长不是正数：{start}-{end}秒。")
        if "声：" not in body:
            issues.append(f"镜头{number}缺少「声：」。")
        if index < len(found) - 1 and not body.rstrip().endswith("硬切。"):
            issues.append(f"镜头{number}不是以「硬切。」收尾。")
        if index == len(found) - 1 and "硬切。" in body:
            issues.append("最后一镜仍写了「硬切。」。")
        last_end = end

    if total is not None and last_end != total:
        issues.append(f"末镜结束于{last_end}秒，但指定总时长是{total}秒。")
    if not (3 <= last_end <= 45):
        issues.append(f"总时长{last_end}秒不在可灵4.5的3–45秒范围内。")
    if shots is not None and len(found) != shots:
        issues.append(f"镜头行数为{len(found)}，不是指定的{shots}镜。")
    if len(found) > 10:
        issues.append(f"镜头数{len(found)}超过硬上限10。")

    summary = {
        "count": len(found),
        "total_seconds": last_end,
        "durations": [end - start for _, start, end, _ in found],
        "has_sound_every_shot": all("声：" in body for *_, body in found),
        "hard_cuts_before_last": all(
            body.rstrip().endswith("硬切。") for *_, body in found[:-1]
        ),
    }
    return issues, summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="Markdown/text file containing the timeline")
    parser.add_argument("--total", type=int, help="Expected total duration in seconds")
    parser.add_argument("--shots", type=int, help="Expected number of shots")
    args = parser.parse_args()

    try:
        text = args.file.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"无法读取文件：{exc}", file=sys.stderr)
        return 2

    issues, summary = check(text, args.total, args.shots)
    print(summary)
    if issues:
        print("\n发现问题：")
        for issue in issues:
            print(f"- {issue}")
        return 1
    print("格式与算术检查通过。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
