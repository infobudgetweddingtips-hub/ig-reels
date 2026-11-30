# -*- coding: utf-8 -*-
"""
build_links.py — Bouwt de linkpagina (docs/index.html) voor de Instagram-bio.

De pagina staat op https://infobudgetweddingtips-hub.github.io/ig-reels/
(en budgetweddingtips.nl/links verwijst daarheen).

Inhoud komt uit docs/links.json:
  "items": blogs van de Reels, elk met date (YYYY-MM-DD), title, emoji, url, img.
  De pagina toont automatisch alleen items waarvan de datum vandaag of eerder is,
  nieuwste bovenaan (max. 8). Zo staat de blog van de Reel van vandaag altijd bovenaan.

Gebruik:
  python3 build_links.py                                 # pagina opnieuw bouwen
  python3 build_links.py --thumb <pin.png> <slug>        # miniatuur maken -> docs/img/<slug>.jpg
"""
import json, os, sys, html
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(BASE, "docs")
UTM = "utm_source=instagram&utm_medium=linkpagina"


def thumb(pin, slug):
    im = Image.open(pin).convert("RGB")
    w, h = im.size
    s = int(w * 0.62)
    x0 = (w - s) // 2
    y0 = int(h * 0.08)
    im.crop((x0, y0, x0 + s, y0 + s)).resize((240, 240), Image.LANCZOS).save(
        os.path.join(DOCS, "img", f"{slug}.jpg"), quality=85)
    print(f"miniatuur: docs/img/{slug}.jpg")


def with_utm(url):
    return url + ("&" if "?" in url else "?") + UTM


def build():
    data = json.load(open(os.path.join(DOCS, "links.json"), encoding="utf-8"))
    items = sorted(data["items"], key=lambda i: i["date"], reverse=True)
    cards = []
    for i in items:
        cards.append(
            f'<a class="card" data-date="{i["date"]}" href="{html.escape(with_utm(i["url"]))}">'
            f'<img src="img/{html.escape(i["img"])}" alt="" loading="lazy">'
            f'<span class="t">{html.escape(i.get("emoji", ""))} {html.escape(i["title"])}</span>'
            f'<span class="arrow">›</span></a>')
    vast = []
    for n, v in enumerate(data.get("vast", [])):
        vast.append(f'<a class="btn{" alt" if n else ""}" href="{html.escape(with_utm(v["url"]))}">{html.escape(v["title"])}</a>')

    page = f"""<!DOCTYPE html>
<html lang="nl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Budget Wedding Tips · links</title>
<meta name="description" content="De nieuwste tips van Budget Wedding Tips: mooi trouwen op een klein budget.">
<meta name="robots" content="noindex">
<style>
@font-face{{font-family:"Playfair";src:url(fonts/PlayfairDisplay-Variable.ttf);font-weight:400 900}}
@font-face{{font-family:"Lato";src:url(fonts/Lato-Regular.ttf);font-weight:400}}
@font-face{{font-family:"Lato";src:url(fonts/Lato-Bold.ttf);font-weight:700}}
*{{box-sizing:border-box}}
body{{margin:0;background:#F6EFE6;color:#2E2420;font-family:Lato,Arial,sans-serif;-webkit-font-smoothing:antialiased}}
main{{max-width:480px;margin:0 auto;padding:40px 20px 48px}}
header{{text-align:center;margin-bottom:28px}}
.pill{{display:inline-block;border:1.5px solid #D9A592;color:#A9573F;background:#FBF7F2;border-radius:99px;padding:5px 14px;font-size:12px;letter-spacing:.14em;font-weight:700}}
h1{{font-family:Playfair,Georgia,serif;font-weight:600;font-size:34px;line-height:1.15;margin:16px 0 8px}}
.accent{{width:36px;height:3px;background:#B86A4E;margin:14px auto}}
.sub{{color:#5A4A42;font-size:16px;line-height:1.5;margin:0}}
h2{{font-family:Playfair,Georgia,serif;font-weight:600;font-size:20px;margin:28px 0 12px}}
.card{{display:flex;align-items:center;gap:14px;background:#FBF7F2;border-radius:16px;padding:10px 16px 10px 10px;margin-bottom:12px;text-decoration:none;color:#2E2420;box-shadow:0 1px 2px rgba(46,36,32,.06),0 4px 14px rgba(46,36,32,.06);transition:transform .15s}}
.card:active{{transform:scale(.98)}}
.card img{{width:64px;height:64px;border-radius:12px;object-fit:cover;flex:none}}
.card .t{{flex:1;font-size:16px;font-weight:700;line-height:1.35}}
.card .arrow{{color:#B86A4E;font-size:26px;line-height:1}}
.card.hidden{{display:none}}
.btn{{display:block;text-align:center;background:#A9573F;color:#FBF5EE;text-decoration:none;font-weight:700;font-size:16px;border-radius:99px;padding:15px 20px;margin-bottom:12px}}
.btn.alt{{background:transparent;color:#A9573F;border:1.5px solid #D9A592}}
footer{{text-align:center;color:#5A4A42;font-size:13px;margin-top:28px}}
footer a{{color:#A9573F}}
</style>
</head>
<body>
<main>
<header>
<span class="pill">BUDGET WEDDING TIPS</span>
<h1>Mooi trouwen op een klein budget</h1>
<div class="accent"></div>
<p class="sub">Tik op de tip die je in onze Reel zag 👇</p>
</header>
<h2>Nieuwste tips</h2>
<div id="cards">
{chr(10).join(cards)}
</div>
<h2>Meer inspiratie</h2>
{chr(10).join(vast)}
<footer>@budgetweddingtips · <a href="{with_utm('https://www.budgetweddingtips.nl')}">budgetweddingtips.nl</a></footer>
</main>
<script>
(function(){{
  var d=new Date(),today=d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+String(d.getDate()).padStart(2,"0");
  var cards=[].slice.call(document.querySelectorAll(".card")),shown=0;
  cards.forEach(function(c){{ if(c.dataset.date>today||shown>=8){{c.classList.add("hidden")}}else{{shown++}} }});
  if(!shown){{cards.slice(0,8).forEach(function(c){{c.classList.remove("hidden")}})}}
}})();
</script>
</body>
</html>
"""
    open(os.path.join(DOCS, "index.html"), "w", encoding="utf-8").write(page)
    print(f"docs/index.html gebouwd ({len(items)} items)")


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--thumb":
        thumb(sys.argv[2], sys.argv[3])
    else:
        build()
