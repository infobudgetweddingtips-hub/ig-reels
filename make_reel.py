# -*- coding: utf-8 -*-
"""
make_reel.py — Maakt van een Pinterest-pin (2:3) een Instagram-Reel (1080x1920, 7 sec).

- Zachte zoom die eindigt op de volledige pin, precies binnen het 3:4-vlak
  dat Instagram in het profielraster toont (dus niets wordt afgesneden).
- Achtergrond in de kleur van de onderrand van de pin.
- Muziek: kiest een nummer uit music/ (rechtenvrij, door Chantal geplaatst),
  met fade-in en fade-out. Zonder mp3's in music/ wordt de Reel stil.

Gebruik:  python3 make_reel.py <pin.png> <uit.mp4> [--muziek music/nummer.mp3]
"""
import sys, os, math, glob, hashlib, subprocess, tempfile, argparse
from PIL import Image

W, H, FPS, SEC = 1080, 1920, 30, 7
BASE = os.path.dirname(os.path.abspath(__file__))


def kies_muziek(naam):
    nummers = sorted(glob.glob(os.path.join(BASE, "music", "*.mp3")) +
                     glob.glob(os.path.join(BASE, "music", "*.m4a")))
    if not nummers:
        return None
    i = int(hashlib.md5(naam.encode()).hexdigest(), 16) % len(nummers)
    return nummers[i]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pin"); ap.add_argument("uit")
    ap.add_argument("--muziek", default=None)
    a = ap.parse_args()

    pin = Image.open(a.pin).convert("RGB")
    strip = pin.crop((0, pin.height - 40, pin.width, pin.height)).resize((1, 1), Image.LANCZOS)
    bg = strip.getpixel((0, 0))
    end_h = 1440
    end_w = round(pin.width * end_h / pin.height)

    with tempfile.TemporaryDirectory() as tmp:
        for f in range(FPS * SEC):
            t = f / (FPS * SEC - 1)
            e = 0.5 - 0.5 * math.cos(math.pi * min(1, t / 0.85))
            s = 0.90 + 0.10 * e
            w, h = round(end_w * s), round(end_h * s)
            fr = Image.new("RGB", (W, H), bg)
            fr.paste(pin.resize((w, h), Image.LANCZOS), ((W - w) // 2, (H - h) // 2))
            fr.save(f"{tmp}/f{f:04d}.jpg", quality=92)

        muziek = a.muziek or kies_muziek(os.path.basename(a.pin))
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/f%04d.jpg"]
        if muziek:
            cmd += ["-ss", "0", "-i", muziek,
                    "-filter:a", f"afade=t=in:d=0.8,afade=t=out:st={SEC-1.5}:d=1.5,volume=0.8",
                    "-c:a", "aac", "-b:a", "160k", "-shortest"]
        cmd += ["-t", str(SEC), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart", a.uit]
        subprocess.run(cmd, check=True)
    print(f"Reel gemaakt: {a.uit}" + (f" (muziek: {os.path.basename(muziek)})" if muziek else " (zonder muziek)"))


if __name__ == "__main__":
    main()
