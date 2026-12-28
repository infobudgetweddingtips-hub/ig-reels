# -*- coding: utf-8 -*-
"""
make_tip_reel.py — "Bespaartip"-Reel (1080x1920, ~9 sec) met de tips IN de video.

Opbouw (zelfde huisstijl als de pins):
  - bovenaan de foto (uit de pin) met een langzame zoom
  - onderaan een kleurvlak met wisselende tekst:
      hook  ->  tip 1  ->  tip 2  ->  tip 3  ->  volg-afsluiter
  - bolletjes laten zien hoeveel tips er nog komen (houdt mensen langer kijken)
  - muziek uit music/ met fade

Gebruik:  python3 make_tip_reel.py tips/<naam>.json reels/<naam>.mp4
JSON: {"pin": "<pad naar pin.png>", "label": "GETUIGE", "hook": "...", "hook_sub": "...",
       "tips": [{"t": "titel", "s": "uitleg"}, ...3x], "eind": "...", "eind_sub": "...",
       "muziek": "music/<bestand>.mp3"}
"""
import sys, os, json, math, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
BASE = os.path.dirname(os.path.abspath(__file__))
F = lambda n, s: ImageFont.truetype(os.path.join(BASE, "fonts", n), s)

def serif(size, weight=600):
    f = F("PlayfairDisplay-Variable.ttf", size)
    try: f.set_variation_by_axes([weight])
    except Exception: pass
    return f

def ease(x):
    x = max(0.0, min(1.0, x)); return 0.5 - 0.5 * math.cos(math.pi * x)

def wrap(draw, text, font, maxw):
    out = []
    for para in text.split("\n"):
        words, line = para.split(), ""
        for w in words:
            t = (line + " " + w).strip()
            if draw.textlength(t, font=font) <= maxw: line = t
            else: out.append(line); line = w
        out.append(line)
    return out

def main():
    spec = json.load(open(sys.argv[1], encoding="utf-8")); uit = sys.argv[2]
    pin = Image.open(spec["pin"]).convert("RGB")
    pw, ph = pin.size
    # kleur van het tekstvlak = onderrand van de pin; tekstkleur licht of donker
    bg = pin.crop((0, ph - 60, pw, ph)).resize((1, 1), Image.LANCZOS).getpixel((0, 0))
    lum = 0.299 * bg[0] + 0.587 * bg[1] + 0.114 * bg[2]
    fg = (251, 245, 238) if lum < 150 else (46, 36, 32)
    sub_c = (235, 222, 210) if lum < 150 else (90, 74, 66)
    acc = (217, 165, 146) if lum < 150 else (184, 106, 78)
    # foto = bovenste deel van de pin (zonder tekstvlak)
    foto = pin.crop((0, int(ph * 0.10), pw, int(ph * 0.56)))
    PH = 1180  # hoogte fotogebied
    HOOK_P = 900  # tijdens de hook begint het tekstvlak hoger
    sc = max(W / foto.width, PH / foto.height) * 1.12
    foto = foto.resize((int(foto.width * sc), int(foto.height * sc)), Image.LANCZOS)

    segs = [("hook", spec["hook"], spec.get("hook_sub", ""), 1.8)]
    for t in spec["tips"]: segs.append(("tip", t["t"], t.get("s", ""), 2.0))
    segs.append(("eind", spec["eind"], spec.get("eind_sub", ""), 1.6))
    total = sum(s[3] for s in segs)
    n_tips = len(spec["tips"])

    # vaste lagen
    grad = Image.new("L", (1, 260))
    for y in range(260): grad.putpixel((0, y), int(255 * ease(y / 259)))
    grad = grad.resize((W, 260))
    f_label = F("Lato-Bold.ttf", 30)
    f_hook = serif(112, 700); f_big = serif(80); f_mid = serif(72); f_sub = F("Lato-Regular.ttf", 44)
    f_handle = F("Lato-Bold.ttf", 34); f_site = F("Lato-Regular.ttf", 28); f_num = F("Lato-Bold.ttf", 30)

    with tempfile.TemporaryDirectory() as tmp:
        nfr = int(total * FPS)
        for i in range(nfr):
            t = i / FPS
            # foto met langzame zoom
            z = 1.0 + 0.08 * (t / total)
            fw, fh = int(W * z), int(PH * z)
            ox = (foto.width - fw) // 2; oy = (foto.height - fh) // 2
            crop = foto.crop((ox, oy, ox + fw, oy + fh)).resize((W, PH), Image.BILINEAR)
            fr = Image.new("RGB", (W, H), bg)
            fr.paste(crop, (0, 0))
            # tijdens de hook staat het tekstvlak hoger; daarna schuift het omlaag
            hook_d = segs[0][3]
            P = int(HOOK_P + (PH - HOOK_P) * ease((t - hook_d + 0.2) / 0.4))
            fr.paste(Image.new("RGB", (W, 260), bg), (0, P - 260), grad)
            fr.paste(bg, (0, P, W, H))
            d = ImageDraw.Draw(fr)
            # label-pil (binnen het 3:4-rastervlak)
            lt = spec.get("label", "BUDGET BRUILOFT").upper()
            lw = d.textlength(lt, font=f_label) + 44
            d.rounded_rectangle((60, 290, 60 + lw, 290 + 56), 28, fill=(251, 247, 242), outline=acc, width=2)
            d.text((82, 302), lt, font=f_label, fill=(169, 87, 63))
            # huidig segment
            acc_t, k = 0, 0
            for k, s in enumerate(segs):
                if t < acc_t + s[3] or k == len(segs) - 1: break
                acc_t += s[3]
            kind, titel, sub, dur = segs[k]
            lt_ = t - acc_t
            # de hook staat er vanaf beeld 1 volledig (geen infaden)
            a = (1.0 if kind == "hook" else min(1.0, lt_ / 0.2)) * (1.0 if (k == len(segs) - 1 or lt_ < dur - 0.15) else max(0.0, (dur - lt_) / 0.15))
            dy = 0 if kind == "hook" else int(24 * (1 - ease(lt_ / 0.3)))
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
            col = lambda c: c + (int(255 * a),)
            font = {"hook": f_hook, "tip": f_mid}.get(kind, f_big)
            tl = wrap(ld, titel, font, W - 160); sl = wrap(ld, sub, f_sub, W - 160) if sub else []
            blok = 40 + (56 if kind == "tip" else 0) + len(tl) * int(font.size * 1.18) + 14 + len(sl) * 54
            y = min(HOOK_P - 20 if kind == "hook" else 1150, 1590 - blok) + dy   # nooit over de bolletjes (y=1622)
            ld.rectangle((80, y, 140, y + 5), fill=col(acc)); y += 40
            if kind == "tip":
                ld.text((80, y), f"TIP {k} VAN {n_tips}", font=f_num, fill=col(acc)); y += 56
            for line in tl:
                ld.text((80, y), line, font=font, fill=col(fg)); y += int(font.size * 1.18)
            y += 14
            for line in sl:
                ld.text((80, y), line, font=f_sub, fill=col(sub_c)); y += 54
            fr.paste(layer, (0, 0), layer)
            d = ImageDraw.Draw(fr)
            # voortgangsbolletjes
            for j in range(len(segs)):
                cx = 80 + j * 34
                d.ellipse((cx, 1622, cx + 16, 1638), fill=fg if j <= k else None, outline=fg, width=2)
            d.text((80, 1690), "@budgetweddingtips", font=f_handle, fill=fg)
            d.text((80, 1736), "budgetweddingtips.nl", font=f_site, fill=sub_c)
            fr.save(f"{tmp}/f{i:04d}.jpg", quality=90)
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/f%04d.jpg"]
        m = spec.get("muziek")
        if m:
            cmd += ["-i", os.path.join(BASE, m), "-filter:a",
                    f"afade=t=in:d=0.8,afade=t=out:st={total-1.5}:d=1.5,volume=0.8", "-c:a", "aac", "-b:a", "160k", "-shortest"]
        cmd += ["-t", f"{total}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", uit]
        subprocess.run(cmd, check=True)
    print(f"Tip-Reel gemaakt: {uit} ({total:.1f}s)")

if __name__ == "__main__":
    main()
