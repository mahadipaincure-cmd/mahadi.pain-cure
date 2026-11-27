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
# ffmpeg লাগবে: Windows -> https://ffmpeg.org/download.html , Mac -> brew install ffmpeg
pip install -r requirements.txt
```
বাংলা লেখার জন্য কম্পিউটারে **Noto Sans Bengali** ফন্ট থাকতে হবে (Google Fonts থেকে ফ্রি)।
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

## যা এই টুলে নেই
vidIQ-এর AI ভিডিও জেনারেশন (Veo/Kling মডেল), 3D অ্যানিমেশন, thumbnail AI, YouTube analytics — এগুলো পেইড AI সার্ভিস, টোকেন ছাড়া বানানো সম্ভব না।
স্ক্রিপ্ট লেখার জন্য Claude-কে বলুন; ছবি Canva/ফোন থেকে নিন; 3D লাগলে ফ্রি **Blender** ব্যবহার করুন।

টেস্ট: `python3 examples/test_studio.py`
