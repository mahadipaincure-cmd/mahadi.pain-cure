#!/usr/bin/env python3
"""Pain-Cure Studio: vidIQ ছাড়াই ভিডিও বানানো ও ভয়েস দেওয়ার টুল (কোনো টোকেন/API key লাগে না)।

  python3 studio.py voice "আপনার লেখা" -o voice.mp3
  python3 studio.py video script.txt -o video.mp4 [--size 1080x1920] [--music bg.mp3]
  python3 studio.py dub input.mp4 --file voice.txt -o dubbed.mp4 [--keep-audio]
"""
import argparse, asyncio, re, shutil, subprocess, sys, tempfile
from pathlib import Path

VOICE = "bn-BD-NabanitaNeural"  # পুরুষ কণ্ঠ: bn-BD-PradeepNeural
FONT = "Nirmala UI" if sys.platform == "win32" else "Noto Sans Bengali"  # Windows-এ বাংলা ফন্ট আগে থেকেই থাকে
# Claude Desktop pipe দিয়ে চালালে Windows-এ cp1252 হয়, বাংলা print করলে crash করে
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")


def run(*cmd, cwd=None):
    subprocess.run([str(c) for c in cmd], check=True, cwd=cwd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         check=True, capture_output=True, text=True).stdout
    return float(out.strip())


def tts(text, out, voice=VOICE, rate="+0%"):
    """Free Microsoft Edge voice (internet লাগে); না পেলে offline espeak-ng দিয়ে।"""
    try:
        import edge_tts
        asyncio.run(edge_tts.Communicate(text, voice, rate=rate).save(str(out)))
        if Path(out).stat().st_size > 0:
            return out
    except Exception as e:
        print(f"  edge-tts কাজ করেনি ({type(e).__name__}), offline espeak-ng ব্যবহার হচ্ছে", file=sys.stderr)
    if not shutil.which("espeak-ng"):
        sys.exit("ইন্টারনেট নেই এবং espeak-ng ইনস্টল নেই। `pip install edge-tts` অথবা espeak-ng ইনস্টল করুন।")
    wav = Path(out).with_suffix(".wav")
    run("espeak-ng", "-v", "bn" if re.search(r"[ঀ-৿]", text) else "en", "-s", "150", "-w", wav, text)
    run("ffmpeg", "-y", "-i", wav, out)
    wav.unlink()
    return out


def chunks(text, total):
    """বাক্য অনুযায়ী ভাগ করে, অক্ষর-সংখ্যার অনুপাতে সময় দেয় -> [(start, end, line)]"""
    parts = [p.strip() for p in re.split(r"(?<=[।.!?])\s+", text.strip()) if p.strip()]
    n = sum(len(p) for p in parts)
    t, res = 0.0, []
    for p in parts:
        d = total * len(p) / n
        res.append((t, t + d, p))
        t += d
    return res


def ass(items, path, w, h, font_size):
    """ASS সাবটাইটেল; complex shaping দিলে বাংলা কার/ফলা ঠিকভাবে বসে।"""
    ts = lambda s: f"{int(s // 3600)}:{int(s % 3600 // 60):02}:{s % 60:05.2f}"
    head = (f"[Script Info]\nScriptType: v4.00+\nPlayResX: {w}\nPlayResY: {h}\nWrapStyle: 0\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV\n"
            f"Style: Default,{FONT},{font_size},&H00FFFFFF,&H00000000,&H80000000,1,1,{max(2, font_size // 15)},0,2,{w // 12},{w // 12},{h // 6}\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Text\n")
    path.write_text(head + "".join(f"Dialogue: 0,{ts(a)},{ts(b)},Default,{line}\n" for a, b, line in items), encoding="utf-8")


def parse_script(text):
    """প্রতিটা প্যারাগ্রাফ = একটা দৃশ্য। শুরুতে [img: path] দিলে সেই ছবি ব্যাকগ্রাউন্ড।"""
    scenes = []
    for para in re.split(r"\n\s*\n", text):
        para = "\n".join(l for l in para.splitlines() if not l.lstrip().startswith("#")).strip()
        if not para:
            continue
        m = re.match(r"\[img:\s*([^\]]+)\]\s*", para)
        scenes.append((m.group(1).strip() if m else None, para[m.end():].strip() if m else para))
    return scenes


def make_video(args):
    w, h = map(int, args.size.split("x"))
    base = Path(args.script).resolve().parent
    scenes = parse_script(Path(args.script).read_text(encoding="utf-8"))
    if not scenes:
        sys.exit("স্ক্রিপ্ট ফাঁকা।")
    colors = ["0x1e3a5f", "0x2d5016", "0x5c1a1a", "0x3d2b56", "0x1a4d4d"]
    with tempfile.TemporaryDirectory() as tmp:
        tmp, clips = Path(tmp), []
        for i, (img, text) in enumerate(scenes):
            print(f"দৃশ্য {i + 1}/{len(scenes)}: {text[:40]}", file=sys.stderr)  # stdout MCP-র জন্য ফাঁকা রাখি
            audio = tts(text, tmp / f"a{i}.mp3", args.voice, args.rate)
            d = duration(audio) + 0.4
            sub = tmp / f"s{i}.ass"
            ass(chunks(text, d), sub, w, h, args.font_size or w // 15)
            if img:
                src = ["-loop", "1", "-i", base / img]
                # ধীরে zoom-in (Ken Burns)
                vf = f"scale={w * 2}:{h * 2}:force_original_aspect_ratio=increase,crop={w * 2}:{h * 2},zoompan=z='min(zoom+0.0008,1.2)':d=1:x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':s={w}x{h}:fps=30,"
            else:
                src = ["-f", "lavfi", "-i", f"color=c={colors[i % len(colors)]}:s={w}x{h}:r=30"]
                vf = ""
            vf += f"ass={sub.name}:shaping=complex,format=yuv420p"
            clip = tmp / f"c{i}.mp4"
            run("ffmpeg", "-y", *src, "-i", audio, "-t", f"{d:.2f}", "-vf", vf, "-af", "apad",
                "-c:v", "libx264", "-preset", "veryfast", "-r", "30", "-c:a", "aac", "-ar", "44100", "-ac", "2", clip, cwd=tmp)
            clips.append(clip)
        lst = tmp / "list.txt"
        lst.write_text("".join(f"file '{c.as_posix()}'\n" for c in clips))
        joined = tmp / "joined.mp4"
        run("ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined)
        if args.music:
            run("ffmpeg", "-y", "-i", joined, "-stream_loop", "-1", "-i", args.music, "-filter_complex",
                "[1:a]volume=0.12[m];[0:a][m]amix=inputs=2:duration=first[a]", "-map", "0:v", "-map", "[a]",
                "-c:v", "copy", "-c:a", "aac", args.output)
        else:
            shutil.copy(joined, args.output)
    print(f"✅ তৈরি: {args.output}", file=sys.stderr)


def dub(args):
    text = Path(args.file).read_text(encoding="utf-8") if args.file else args.text
    with tempfile.TemporaryDirectory() as tmp:
        audio = tts(text, Path(tmp) / "v.mp3", args.voice, args.rate)
        if args.keep_audio:  # আসল আওয়াজ হালকা করে ভয়েস উপরে
            mix = ["-filter_complex", "[0:a]volume=0.2[o];[o][1:a]amix=inputs=2:duration=longest[a]", "-map", "0:v", "-map", "[a]"]
        else:
            mix = ["-map", "0:v", "-map", "1:a"]
        run("ffmpeg", "-y", "-i", args.input, "-i", audio, *mix, "-c:v", "copy", "-c:a", "aac", args.output)
    print(f"✅ তৈরি: {args.output}", file=sys.stderr)


def main():
    p = argparse.ArgumentParser(description="vidIQ ছাড়া ভিডিও + ভয়েস টুল")
    sp = p.add_subparsers(dest="cmd", required=True)
    for name in ("voice", "video", "dub"):
        s = sp.add_parser(name)
        s.add_argument("--voice", default=VOICE, help="যেমন bn-BD-PradeepNeural, en-US-AriaNeural")
        s.add_argument("--rate", default="+0%", help="কথার গতি, যেমন +10%% বা -10%%")
        s.add_argument("-o", "--output", required=True)
        if name == "voice":
            s.add_argument("text", nargs="?")
            s.add_argument("--file")
        elif name == "video":
            s.add_argument("script")
            s.add_argument("--size", default="1080x1920", help="1080x1920 (Shorts/Reels) বা 1920x1080 (YouTube)")
            s.add_argument("--music", help="ব্যাকগ্রাউন্ড মিউজিক ফাইল")
            s.add_argument("--font-size", type=int, help="ডিফল্ট: ভিডিও প্রস্থ/15")
        else:
            s.add_argument("input")
            s.add_argument("text", nargs="?")
            s.add_argument("--file")
            s.add_argument("--keep-audio", action="store_true")
    a = p.parse_args()
    if a.cmd in ("voice", "dub") and not (a.text or a.file):
        p.error("লেখা দিন অথবা --file দিন")
    if a.cmd == "voice":
        tts(Path(a.file).read_text(encoding="utf-8") if a.file else a.text, a.output, a.voice, a.rate)
        print(f"✅ তৈরি: {a.output}", file=sys.stderr)
    else:
        (make_video if a.cmd == "video" else dub)(a)


if __name__ == "__main__":
    main()
