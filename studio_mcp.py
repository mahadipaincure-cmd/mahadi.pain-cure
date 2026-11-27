#!/usr/bin/env python3
"""Pain-Cure Studio MCP: Claude-এর ভেতরে Canva + ভিডিও এডিটরের মতো কাজ।

Claude নিজেই ডিজাইন/অ্যানিমেশন (HTML/CSS/JS, 3D-র জন্য three.js) লেখে, এই সার্ভার
সেটা আপনার কম্পিউটারে ছবি/MP4 বানায়। ভয়েস ও ভিডিও জোড়া লাগানো লোকালি ffmpeg দিয়ে হয়।
"""
import argparse, asyncio, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

from mcp.server.fastmcp import FastMCP, Image

import studio

OUT = Path(os.environ.get("STUDIO_OUT", Path.home() / "PainCureStudio")).expanduser()
OUT.mkdir(parents=True, exist_ok=True)

INSTRUCTIONS = """Pain-Cure Studio: you are the designer and editor; these tools render on the user's machine.
- Image/post/thumbnail: write a full HTML page (inline CSS, fixed px size = width x height) and call design_image. Look at the returned picture and fix problems before telling the user it is done.
- Animated video / motion graphics / 3D: write HTML whose motion is driven by CSS animations (they are seeked frame by frame) and/or a global `window.renderFrame = (t) => {...}` (t = seconds; use it for canvas or three.js 3D — never rely on requestAnimationFrame timing). Call animate_video, then preview_frame at a few times to check it.
- Bengali text: font-family 'Noto Sans Bengali', 'Nirmala UI', sans-serif (Nirmala UI ships with Windows).
- Voice: call voiceover first; it returns the duration. Make the animation that long and pass the mp3 as `audio` to animate_video. Use dub_video to put a voice on an existing video, slideshow_video for quick scripts with photos.
- Relative paths resolve inside the studio folder (images the HTML uses should be there too)."""

mcp = FastMCP("paincure-studio", instructions=INSTRUCTIONS)

SEEK_JS = """async (t) => {
  document.getAnimations().forEach(a => { a.pause(); a.currentTime = t * 1000; });
  if (window.renderFrame) await window.renderFrame(t);
}"""


def p(path):
    path = Path(path).expanduser()
    return path if path.is_absolute() else OUT / path


async def open_page(html, width, height):
    from playwright.async_api import async_playwright
    pw = await async_playwright().start()
    browser = await pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or None)
    page = await browser.new_page(viewport={"width": width, "height": height})
    page.errors = []  # JS ভুল Claude-কে ফেরত দিই যাতে নিজে ঠিক করতে পারে
    page.on("pageerror", lambda e: page.errors.append(str(e)))
    page.on("requestfailed", lambda r: page.errors.append(f"failed to load {r.url}"))
    src = Path(html).expanduser() if len(html) < 500 and html.endswith(".html") else None
    if src is None:  # লোকাল ফাইল হিসেবে খুলি যাতে relative ছবি পাওয়া যায়
        src = OUT / "_page.html"
        src.write_text(html, encoding="utf-8")
    await page.goto(p(src).as_uri(), wait_until="networkidle")
    await page.evaluate("document.fonts.ready")
    return pw, browser, page


def errors(page):
    return ("\nPAGE ERRORS:\n" + "\n".join(page.errors[:10])) if page.errors else ""


@mcp.tool()
async def design_image(html: str, output: str = "design.png", width: int = 1080, height: int = 1080) -> list:
    """HTML ডিজাইন (পোস্ট, থাম্বনেইল, পোস্টার) থেকে PNG বানায়। html = পুরো HTML লেখা বা .html ফাইলের পাথ। YouTube thumbnail 1280x720, Reels 1080x1920।"""
    pw, browser, page = await open_page(html, width, height)
    try:
        await page.evaluate(SEEK_JS, 0)
        out = p(output)
        await page.screenshot(path=str(out))
    finally:
        await browser.close(); await pw.stop()
    return [f"saved: {out}" + errors(page), Image(path=str(out))]


@mcp.tool()
async def animate_video(html: str, duration: float, output: str = "animation.mp4", width: int = 1080,
                        height: int = 1920, fps: int = 30, audio: str | None = None, music: str | None = None) -> str:
    """HTML/CSS/JS অ্যানিমেশন (2D মোশন গ্রাফিক্স বা three.js 3D) ফ্রেম ধরে ধরে MP4 বানায়।
    audio = ভয়েসের mp3 (ভিডিওর সাথে বসবে), music = হালকা ব্যাকগ্রাউন্ড মিউজিক।"""
    out = p(output)
    cmd = ["ffmpeg", "-y", "-f", "image2pipe", "-framerate", str(fps), "-i", "-"]
    if audio:
        cmd += ["-i", str(p(audio))]
    if music:
        cmd += ["-stream_loop", "-1", "-i", str(p(music))]
    if audio and music:
        cmd += ["-filter_complex", "[2:a]volume=0.12[m];[1:a][m]amix=inputs=2:duration=first[a]", "-map", "0:v", "-map", "[a]"]
    elif audio or music:
        cmd += ["-map", "0:v", "-map", "1:a", *(["-af", "volume=0.3"] if music else [])]
    cmd += ["-t", str(duration), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast", "-c:a", "aac", str(out)]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    pw, browser, page = await open_page(html, width, height)
    try:
        for i in range(round(duration * fps)):
            await page.evaluate(SEEK_JS, i / fps)
            ff.stdin.write(await page.screenshot(type="png"))
    finally:
        await browser.close(); await pw.stop()
        ff.stdin.close()
        err = ff.stderr.read().decode(errors="ignore")
        ff.wait()
    if ff.returncode:
        raise RuntimeError(err[-1500:])
    return f"saved: {out} ({duration}s, {width}x{height}). Check it with preview_frame." + errors(page)


@mcp.tool()
async def voiceover(text: str, output: str = "voice.mp3", voice: str = studio.VOICE, rate: str = "+0%") -> str:
    """লেখা থেকে ভয়েস (mp3)। voice: bn-BD-NabanitaNeural (মহিলা), bn-BD-PradeepNeural (পুরুষ), en-US-AriaNeural ইত্যাদি। rate যেমন '+10%'."""
    out = p(output)
    await asyncio.to_thread(studio.tts, text, out, voice, rate)
    return f"saved: {out}, duration {studio.duration(out):.2f}s"


@mcp.tool()
async def dub_video(input: str, text: str, output: str = "dubbed.mp4", keep_audio: bool = False,
              voice: str = studio.VOICE, rate: str = "+0%") -> str:
    """আগে থেকে থাকা ভিডিওতে ভয়েস দেয়। keep_audio=True হলে আসল আওয়াজ হালকা করে রাখে।"""
    await asyncio.to_thread(studio.dub, argparse.Namespace(input=p(input), text=text, file=None, output=p(output),
                                  keep_audio=keep_audio, voice=voice, rate=rate))
    return f"saved: {p(output)}"


@mcp.tool()
async def slideshow_video(script: str, output: str = "slideshow.mp4", size: str = "1080x1920", music: str | None = None,
                    voice: str = studio.VOICE, rate: str = "+0%") -> str:
    """দ্রুত ভিডিও: প্রতিটা প্যারাগ্রাফ একটা দৃশ্য (ভয়েস + বাংলা সাবটাইটেল)। শুরুতে [img: ছবি.jpg] দিলে সেই ছবি zoom সহ।"""
    f = OUT / "_script.txt"
    f.write_text(script, encoding="utf-8")
    await asyncio.to_thread(studio.make_video, argparse.Namespace(script=f, output=p(output), size=size, music=music and p(music),
                                         voice=voice, rate=rate, font_size=None))
    return f"saved: {p(output)}"


@mcp.tool()
def preview_frame(video: str, time: float = 0.0) -> list:
    """ভিডিওর নির্দিষ্ট সময়ের একটা ফ্রেম দেখায়, যাতে Claude রেজাল্ট নিজে চেক করতে পারে।"""
    out = Path(tempfile.mktemp(suffix=".png", dir=OUT))
    studio.run("ffmpeg", "-y", "-ss", time, "-i", p(video), "-frames:v", "1", "-vf", "scale=540:-1", out)
    data = out.read_bytes(); out.unlink()
    return [f"{video} @ {time}s (duration {studio.duration(p(video)):.2f}s)", Image(data=data, format="png")]


@mcp.tool()
def list_files() -> str:
    """স্টুডিও ফোল্ডারের ফাইলগুলো দেখায়।"""
    return f"{OUT}\n" + "\n".join(sorted(f.name for f in OUT.iterdir() if not f.name.startswith("_")))


def claude_config():
    """Claude Desktop-এর config ফাইলের জায়গা (Windows Store ভার্সনেরটাও)।"""
    if sys.platform == "win32":
        store = sorted(Path(os.environ["LOCALAPPDATA"], "Packages").glob("Claude_*/LocalCache/Roaming/Claude"))
        return (store[0] if store else Path(os.environ["APPDATA"], "Claude")) / "claude_desktop_config.json"
    if sys.platform == "darwin":
        return Path.home() / "Library/Application Support/Claude/claude_desktop_config.json"
    return Path.home() / ".config/Claude/claude_desktop_config.json"


def install(cfg):
    """অন্য কানেক্টরগুলো না মুছে paincure-studio যোগ করে।"""
    data = json.loads(cfg.read_text(encoding="utf-8") or "{}") if cfg.exists() else {}
    data.setdefault("mcpServers", {})["paincure-studio"] = {"command": sys.executable,
                                                            "args": [str(Path(__file__).resolve())]}
    cfg.parent.mkdir(parents=True, exist_ok=True)
    cfg.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return cfg


if __name__ == "__main__":
    if sys.argv[1:] == ["--install"]:
        print(f"✅ Claude Desktop-এ যোগ হয়েছে: {install(claude_config())}\nClaude Desktop পুরো বন্ধ করে (tray থেকে Quit) আবার খুলুন।")
        if not shutil.which("ffmpeg"):
            print("⚠️ ffmpeg পাওয়া যাচ্ছে না। কম্পিউটার একবার রিস্টার্ট দিন।")
    else:
        mcp.run()
