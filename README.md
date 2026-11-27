# mahadi.pain-cure — Pain-Cure Studio

vidIQ না থাকলে, কানেক্টর বন্ধ থাকলে, বা টোকেন শেষ হয়ে গেলে এই টুল দিয়ে ভিডিও বানানো আর ভয়েস দেওয়া যাবে।
**কোনো API key বা টোকেন লাগে না।**

| vidIQ-এর কাজ | এখানে কোন কমান্ড |
|---|---|
| Voiceover তৈরি (`vidiq_voiceover_generate`) | `studio.py voice` |
| স্ক্রিপ্ট থেকে ভিডিও (`vidiq_generate_video`) | `studio.py video` |
| ভিডিওতে ভয়েস বসানো (`vidiq_edit_media`) | `studio.py dub` |

## একবার সেটআপ
```bash
# Windows: নিচের setup-windows.bat চালালেই সব হয়ে যায়। Mac: brew install ffmpeg
pip install -r requirements.txt
```
বাংলা ফন্ট: Windows-এ Nirmala UI আগে থেকেই আছে; Mac/Linux-এ **Noto Sans Bengali** লাগবে (Google Fonts থেকে ফ্রি)।
Windows-এ কমান্ডে `python3`-এর বদলে `python` লিখবেন।
ইন্টারনেট না থাকলে `espeak-ng` ইনস্টল থাকলে সেটা দিয়ে ভয়েস হবে (রোবটিক শোনাবে, তবে কাজ চলবে)।

## ব্যবহার
```bash
# ১. শুধু ভয়েস
python3 studio.py voice "কোমর ব্যথা দূর করার তিনটি উপায়" -o voice.mp3

# ২. স্ক্রিপ্ট থেকে পুরো ভিডিও (ভয়েস + বাংলা সাবটাইটেল + ছবি zoom)
python3 studio.py video examples/script.txt -o short.mp4                  # Shorts/Reels 9:16
python3 studio.py video examples/script.txt -o yt.mp4 --size 1920x1080   # YouTube 16:9
python3 studio.py video examples/script.txt -o short.mp4 --music bg.mp3  # ব্যাকগ্রাউন্ড মিউজিকসহ

# ৩. আগে থেকে থাকা ভিডিওতে ভয়েস দেওয়া
python3 studio.py dub raw.mp4 --file voice.txt -o final.mp4               # আসল আওয়াজ বাদ
python3 studio.py dub raw.mp4 --file voice.txt -o final.mp4 --keep-audio  # আসল আওয়াজ হালকা রেখে
```
কণ্ঠ বদলাতে: `--voice bn-BD-PradeepNeural` (পুরুষ), `--voice en-US-AriaNeural` (ইংরেজি)। গতি: `--rate +10%`।
সব কণ্ঠের লিস্ট: `edge-tts --list-voices`

## স্ক্রিপ্ট ফাইল কীভাবে লিখবেন
`examples/script.txt` দেখুন। প্রতিটা প্যারাগ্রাফ (মাঝে ফাঁকা লাইন) = একটা দৃশ্য।
ছবি দিতে চাইলে প্যারাগ্রাফের শুরুতে `[img: photos/back-pain.jpg]` লিখুন; না দিলে রঙিন ব্যাকগ্রাউন্ড হবে।
`#` দিয়ে শুরু করা লাইন বাদ যায়।

## Claude-এর ভেতরে স্টুডিও (MCP কানেক্টর) — মূল জিনিস
`studio_mcp.py` একটা লোকাল MCP সার্ভার। এটা যোগ করলে Claude নিজেই ডিজাইনার আর এডিটরের কাজ করে:
ডিজাইন বা অ্যানিমেশন লেখে, এই সার্ভার আপনার কম্পিউটারে ছবি বা MP4 বানায়, তারপর Claude রেজাল্ট দেখে নিজেই ঠিক করে।
টাকা যায় শুধু Claude-এর সাবস্ক্রিপশনে; Canva, vidIQ বা অন্য কোনো অ্যাকাউন্ট লাগে না।

| টুল | কাজ |
|---|---|
| `design_image` | পোস্ট, থাম্বনেইল, পোস্টার PNG (Canva-র মতো) |
| `animate_video` | মোশন গ্রাফিক্স / টেক্সট অ্যানিমেশন / three.js দিয়ে 3D → MP4, ভয়েস আর মিউজিকসহ |
| `voiceover` | লেখা থেকে বাংলা/ইংরেজি ভয়েস |
| `dub_video` | আগের ভিডিওতে ভয়েস বসানো |
| `slideshow_video` | ছবি + ভয়েস + সাবটাইটেল দিয়ে দ্রুত ভিডিও |
| `preview_frame`, `list_files` | রেজাল্ট দেখা/চেক করা |

**Windows 10/11-এ সেটআপ (একবার, ৫-১০ মিনিট):**
1. https://www.python.org/downloads/ থেকে Python ইনস্টল করুন। ইনস্টলের প্রথম পেজে **"Add python.exe to PATH"** টিক দিতে ভুলবেন না।
2. এই রিপোজিটরি ZIP হিসেবে ডাউনলোড করে আনজিপ করুন (GitHub → Code → Download ZIP)।
3. ফোল্ডারের ভেতরে **`setup-windows.bat`**-এ ডাবল-ক্লিক করুন। এটা ffmpeg, Python প্যাকেজ আর ব্রাউজার ইনস্টল করে Claude Desktop-এ কানেক্টর যোগ করে দেবে। আপনার আগের কানেক্টরগুলো মুছবে না।
4. Claude Desktop পুরো বন্ধ করুন (টাস্কবারের কোণে Claude আইকনে রাইট-ক্লিক → Quit), তারপর আবার খুলুন।

বাংলা ফন্ট নিয়ে চিন্তা নেই: Windows-এ "Nirmala UI" নামে বাংলা ফন্ট আগে থেকেই থাকে, টুল সেটাই ব্যবহার করে।
অফিসের পিসিতে winget বা ইনস্টল ব্লক থাকলে IT-কে বলতে হতে পারে। ffmpeg হাতে ইনস্টল করতে হলে: https://www.gyan.dev/ffmpeg/builds/

**Mac/Linux:** `pip install -r requirements.txt && playwright install chromium && python3 studio_mcp.py --install`
**Claude Code:** `claude mcp add paincure-studio -- python /path/to/mahadi.pain-cure/studio_mcp.py`

সব ফাইল জমা হয় `~/PainCureStudio` ফোল্ডারে (বদলাতে চাইলে `STUDIO_OUT` env দিন)।
তারপর Claude-কে শুধু বলুন: *"কোমর ব্যথা নিয়ে ১৫ সেকেন্ডের একটা Reels বানাও, বাংলা ভয়েসসহ, শেষে 3D অ্যানিমেশন"*।

## যা এই টুলে নেই
- আসল মানুষের মতো দেখতে AI ভিডিও (Veo/Kling ধরনের) আর ফটোরিয়েলিস্টিক AI ছবি: Claude ছবি/ভিডিও "জেনারেট" করতে পারে না, কোড দিয়ে ডিজাইন/অ্যানিমেশন আঁকে। আসল ফুটেজ বা ছবি আপনার ফোন থেকে দিন।
- ভয়েস: Claude নিজে কথা বলতে পারে না। তাই Microsoft Edge-এর ফ্রি কণ্ঠ ব্যবহার হয় (কোনো অ্যাকাউন্ট/টাকা লাগে না, ইন্টারনেট লাগে); ইন্টারনেট না থাকলে লোকাল espeak-ng।
- YouTube analytics/keyword ডেটা।

টেস্ট: `python3 examples/test_studio.py`


