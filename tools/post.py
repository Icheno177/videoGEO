"""Local edit helpers. Time arguments are seconds, relative to the clip."""
import argparse
import json
import math
from pathlib import Path

from media import RATE, ffmpeg, samples


def stamp(seconds):
    minutes, millis = divmod(round(seconds * 1000), 60000)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{millis // 1000:02},{millis % 1000:03}"


def subtitles(rows, output):
    entries = []
    last = 0
    for i, (start, end, line) in enumerate(rows, 1):
        if not last <= start < end or stamp(start) == stamp(end) or not line.strip():
            raise ValueError(f"第 {i} 条字幕为空、重叠或过短")
        entries.append(f"{i}\n{stamp(start)} --> {stamp(end)}\n{line.strip()}\n")
        last = end
    with output.open("x", encoding="utf-8-sig") as stream:
        stream.write("\n".join(entries))


def accents(source):
    import numpy as np
    data = samples(source)
    window = 256
    if len(data) < window * 2:
        raise ValueError("音轨太短")
    windows = np.lib.stride_tricks.sliding_window_view(data, window)[::80]
    spectrum = np.log1p(np.abs(np.fft.rfft(windows * np.hanning(window))))
    flux = np.maximum(0, np.diff(spectrum, axis=0)).sum(axis=1)
    threshold = np.percentile(flux, 85)
    for i, strength in enumerate(flux):
        if strength > threshold and strength == max(flux[max(0, i-10):i+11]):
            print(f"{(i+1)*0.01 + window/(2*RATE):.3f} s  {strength:.1f}")


def render(plan, output):
    fps = plan["fps"]
    points = plan["points"]
    if not 0 < fps <= 120 or len(points) < 2 or points[0] != [0, 0]:
        raise ValueError("检查帧率和起始点")
    args = ["-i", plan["video"], "-i", plan["audio"]]
    filters = []
    labels = []
    for i, ((a, b), (c, d)) in enumerate(zip(points, points[1:])):
        if not (0 <= a < c < math.inf and 0 <= b < d < math.inf):
            raise ValueError("源时间与目标时间均须递增")
        frames = round(d * fps) - round(b * fps)
        if frames < 1:
            raise ValueError("目标区间不足一帧")
        filters.append(
            f"[0:v]trim=start={a}:end={c},settb=AVTB,setpts=(PTS-STARTPTS)*{(d-b)/(c-a)},"
            f"fps={fps},tpad=stop_mode=clone:stop_duration=1,trim=end_frame={frames},"
            f"setpts=PTS-STARTPTS[s{i}]"
        )
        labels.append(f"[s{i}]")
    filters.append("".join(labels) + f"concat=n={len(labels)}:v=1:a=0[base]")
    current = "base"
    for i, (time, image) in enumerate(plan.get("layers", [])):
        if not 0 <= time < points[-1][1]:
            raise ValueError("图层时码超出视频")
        args.extend(["-i", image])
        filters.append(f"[{current}][{i+2}:v]overlay=0:0:enable='gte(t,{time})'[layer{i}]")
        current = f"layer{i}"
    ffmpeg("-loglevel", "error", *args, "-filter_complex", ";".join(filters), "-map", f"[{current}]",
           "-map", "1:a:0", "-t", points[-1][1], "-c:v", "libx264", "-crf", "17",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", output)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["accents", "srt", "render"])
    parser.add_argument("source", type=Path)
    parser.add_argument("output", nargs="?", type=Path)
    args = parser.parse_args()
    if args.mode == "accents":
        accents(args.source)
        return
    if not args.output:
        parser.error("提供新输出文件名")
    plan = json.loads(args.source.read_text(encoding="utf-8-sig"))
    if args.mode == "srt":
        subtitles(plan, args.output)
    else:
        render(plan, args.output)


if __name__ == "__main__":
    main()
