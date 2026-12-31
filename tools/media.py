"""Local short-video diagnostics. All media outputs are new files."""
import argparse
import math
from pathlib import Path
import shutil
import subprocess


def ffmpeg(*args, capture=False):
    binary = shutil.which("ffmpeg")
    if not binary:
        from imageio_ffmpeg import get_ffmpeg_exe
        binary = get_ffmpeg_exe()
    return subprocess.run(
        [binary, "-hide_banner", "-nostdin", "-n", *map(str, args)],
        stdout=subprocess.PIPE if capture else None, check=True
    ).stdout


RATE = 8000


def samples(source):
    import numpy as np
    raw = ffmpeg("-v", "error", "-i", source, "-map", "0:a:0", "-t", 120,
                 "-ac", 1, "-ar", RATE, "-f", "s16le", "-", capture=True)
    return np.frombuffer(raw, dtype="<i2").astype(float)


def align(reference, export):
    import numpy as np
    x, y = samples(reference), samples(export)
    length = min(len(x), len(y))
    window = min(RATE * 2, length // 3)
    if window < RATE // 4:
        raise SystemExit("音频太短，无法比较三个区间")
    for start in (0, (length - window) // 2, length - window):
        left = max(0, start - 2 * RATE)
        fragment = y[left:start + window + 2 * RATE]
        target = x[start:start + window]
        size = len(fragment) + window - 1
        product = np.fft.rfft(fragment, size) * np.fft.rfft(target[::-1], size)
        dots = np.fft.irfft(product, size)[window - 1:len(fragment)]
        sums = np.r_[0, np.cumsum(fragment ** 2)]
        energy = sums[window:] - sums[:-window]
        scores = dots / np.maximum(1, np.sqrt(energy * np.dot(target, target)))
        peak = int(scores.argmax())
        score = scores[peak]
        scores[max(0, peak - 160):peak + 161] = -1
        label = f"参考 {start / RATE:.3f}s"
        if score < 0.5 or score - scores.max() < 0.08:
            print(label, "待复核，相关不足或多个相似位置")
        else:
            offset = (left + peak - start) / RATE
            print(label, f"声音偏移 {offset:+.4f}s，相关 {score:.2f}")


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("probe", "audio", "frames", "align"):
        sub = commands.add_parser(command)
        sub.add_argument("source", type=Path)
        if command == "align":
            sub.add_argument("export", type=Path)
        if command in ("frames", "audio"):
            sub.add_argument("output", type=Path)
        if command == "frames":
            sub.add_argument("interval", type=float)
        if command == "audio":
            sub.add_argument("start", type=float)
            sub.add_argument("end", type=float)
    args = parser.parse_args()
    if args.command == "align":
        align(args.source, args.export)
    elif args.command == "probe":
        ffmpeg("-i", args.source, "-map", "0:a:0?", "-map", "0:v:0?",
               "-af", "silencedetect=n=-50dB:d=0.2,astats", "-f", "null", "-")
    elif args.command == "audio":
        if not 0 <= args.start < args.end < math.inf:
            parser.error("检查起止秒数")
        ffmpeg("-i", args.source, "-map", "0:a:0", "-af",
               f"atrim=start={args.start}:end={args.end},asetpts=PTS-STARTPTS",
               "-c:a", "pcm_s24le", "-f", "wav", args.output)
    else:
        if not 0 < args.interval < math.inf:
            parser.error("采样间隔须为有限正数")
        if not args.source.is_file():
            parser.error("找不到原片")
        args.output.mkdir()
        filters = f"fps=1/{args.interval}:round=up,scale=240:-2,tile=5x5"
        ffmpeg("-i", args.source, "-map", "0:v:0", "-vf", filters,
               "-fps_mode", "passthrough", args.output / "page-%04d.jpg")


if __name__ == "__main__":
    main()
