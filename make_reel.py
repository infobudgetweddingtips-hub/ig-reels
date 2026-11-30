# -*- coding: utf-8 -*-
"""
make_reel.py — Maakt van een Pinterest-pin (2:3) een Instagram-Reel (1080x1920, 7 sec).

- Een rustige beweging die eindigt op de volledige pin, precies binnen het 3:4-vlak
  dat Instagram in het profielraster toont (dus niets wordt afgesneden).
  Effecten: inzoomen, uitzoomen, omhoog (schuift van onderen in beeld), infaden.
  Zonder --effect wordt er automatisch één gekozen (wisselt per pin).
- Achtergrond in de kleur van de onderrand van de pin.
- Muziek: kiest een nummer uit music/ (rechtenvrij, door Chantal geplaatst),
  met fade-in en fade-out. Zonder mp3's in music/ wordt de Reel stil.

Gebruik:  python3 make_reel.py <pin.png> <uit.mp4> [--effect inzoomen|uitzoomen|omhoog|infaden] [--muziek music/nummer.mp3]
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


EFFECTEN = ["inzoomen", "omhoog", "uitzoomen", "infaden"]


def ease(x):
    x = max(0.0, min(1.0, x))
    return 0.5 - 0.5 * math.cos(math.pi * x)


def frame_params(effect, t):
    """Geeft (schaal, y-verschuiving in px, dekking 0-1) voor tijdstip t (0..1)."""
    e = ease(t / 0.85)  # laatste ~1 seconde staat het beeld stil
    if effect == "inzoomen":
        return 0.90 + 0.10 * e, 0, 1.0
    if effect == "uitzoomen":
        return 1.18 - 0.18 * e, 0, 1.0
    if effect == "omhoog":
        return 0.97 + 0.03 * e, round(260 * (1 - e)), min(1.0, t / 0.25)
    if effect == "infaden":
        return 0.95 + 0.05 * e, 0, ease(t / 0.55)
    raise ValueError(f"onbekend effect: {effect}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pin"); ap.add_argument("uit")
    ap.add_argument("--muziek", default=None)
    ap.add_argument("--effect", choices=EFFECTEN, default=None)
    a = ap.parse_args()

    pin = Image.open(a.pin).convert("RGB")
    strip = pin.crop((0, pin.height - 40, pin.width, pin.height)).resize((1, 1), Image.LANCZOS)
    bg = strip.getpixel((0, 0))
    end_h = 1440
    end_w = round(pin.width * end_h / pin.height)

    effect = a.effect or EFFECTEN[int(hashlib.md5(os.path.basename(a.uit).encode()).hexdigest(), 16) % len(EFFECTEN)]
    groot = pin.resize((round(end_w * 1.18), round(end_h * 1.18)), Image.LANCZOS)

    with tempfile.TemporaryDirectory() as tmp:
        for f in range(FPS * SEC):
            t = f / (FPS * SEC - 1)
            s, dy, alpha = frame_params(effect, t)
            w, h = round(end_w * s), round(end_h * s)
            fr = Image.new("RGB", (W, H), bg)
            laag = groot.resize((w, h), Image.LANCZOS)
            if alpha < 1.0:
                laag = Image.blend(Image.new("RGB", (w, h), bg), laag, alpha)
            fr.paste(laag, ((W - w) // 2, (H - h) // 2 + dy))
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
    print(f"Reel gemaakt: {a.uit} [effect: {effect}]" + (f" (muziek: {os.path.basename(muziek)})" if muziek else " (zonder muziek)"))


if __name__ == "__main__":
    main()
