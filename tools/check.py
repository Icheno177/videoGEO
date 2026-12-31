"""Validate explicit delivery constraints, independently of any generation service."""
import argparse
import json
import math
from pathlib import Path
import re


def check(plan, prompt):
    errors = []
    duration = plan["duration"]
    limit = plan["max_chars"]
    if not math.isfinite(duration) or duration <= 0 or limit <= 0:
        errors.append("时长和字符预算必须为正")
    if not prompt.strip() or len(prompt) > limit:
        errors.append(f"提示词长度异常 {len(prompt)}/{limit}")
    for phrase in plan["required"]:
        if phrase not in prompt:
            errors.append(f"缺少 {phrase}")
    for phrase in plan["forbidden"]:
        if phrase in prompt:
            errors.append(f"残留旧要求 {phrase}")
    references = set(re.findall(r"(?:图片|图|视频|音频)\s*[0-9]+", prompt))
    references = {re.sub(r"\s+", "", name) for name in references}
    for name in sorted(references.difference(plan["inputs"])):
        errors.append(f"不存在的输入 {name}")
    previous = {}
    for event in plan["events"]:
        track, label, prepare, hit, end = event
        if not 0 <= prepare <= hit < end <= duration:
            errors.append(f"{label} 时间越界或倒置")
        if prepare < previous.get(track, 0):
            errors.append(f"{track} 在 {label} 处发生冲突")
        previous[track] = end
    for expected in plan.get("bindings", []):
        time, action = expected
        pattern = rf"(?<![0-9.]){re.escape(str(time))}秒[^。；\n]*?{re.escape(action)}"
        if not re.search(pattern, prompt):
            errors.append(f"复查时码和原句 {time}秒 {action}")
    return errors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("plan", type=Path)
    parser.add_argument("prompt", type=Path, nargs="?")
    args = parser.parse_args()
    plan = json.loads(args.plan.read_text(encoding="utf-8-sig"))
    prompt = args.prompt.read_text(encoding="utf-8-sig") if args.prompt else plan["prompt"]
    errors = check(plan, prompt)
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"显式约束通过，{len(prompt)} 字符，{len(plan['events'])} 个事件。未验证成片。")


if __name__ == "__main__":
    main()
