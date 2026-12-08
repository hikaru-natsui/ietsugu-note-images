"""背景・アイコン・ロゴに日本語の文字を重ねて、note用の3枚（1280x670）を作る。これまでのnote画像の型（紺とオレンジの太字・チェック・左上ロゴ）に合わせる。"""
import asyncio, base64, html, pathlib
from playwright.async_api import async_playwright

NAVY, ORANGE = "#1d2b4f", "#ef7d2d"
CSS = f"""*{{margin:0;box-sizing:border-box}} body{{width:1280px;height:670px;overflow:hidden;position:relative;
font-family:'Noto Sans CJK JP','Noto Sans JP',sans-serif;color:{NAVY}}}
.bg{{position:absolute;inset:0;background-size:cover;background-position:center}}
.fade{{position:absolute;inset:0;background:linear-gradient(90deg,rgba(255,255,255,.96) 0%,rgba(255,255,255,.9) 45%,rgba(255,255,255,0) 70%)}}
.soft{{position:absolute;inset:0;background:rgba(255,255,255,.72)}}
.logo{{position:absolute;left:40px;top:30px;height:70px}}
h1{{font-weight:900;font-size:76px;line-height:1.22;letter-spacing:.01em}}
.o{{color:{ORANGE}}} .ul{{display:inline-block;border-bottom:8px solid rgba(239,125,45,.35)}}
.chk{{display:flex;align-items:center;gap:16px;font-size:38px;font-weight:900;padding:10px 0;border-bottom:2px solid rgba(29,43,79,.12)}}
.chk i{{flex:none;width:46px;height:46px;border-radius:50%;background:{ORANGE};position:relative}}
.chk i:after{{content:'';position:absolute;left:16px;top:8px;width:11px;height:22px;border:solid #fff;border-width:0 6px 6px 0;transform:rotate(40deg)}}
.pill{{background:{NAVY};color:#fff;font-weight:900;font-size:30px;border-radius:999px;padding:12px 26px;text-align:center}}
.card{{background:rgba(255,255,255,.93);border-radius:28px;box-shadow:0 10px 30px rgba(29,43,79,.12)}}
"""


def _uri(p):
    return "data:image/png;base64," + base64.b64encode(pathlib.Path(p).read_bytes()).decode()


def _t(s):
    return html.escape(s)


def pages(req, work):
    logo = f'<img class=logo src="{_uri(work / "logo.png")}">'
    bg = _uri(work / "bg.png")
    h = req["header"]
    lines = "".join(f'<div class="{"o ul" if i == len(h["title_lines"]) - 1 else ""}">{_t(l)}</div>' for i, l in enumerate(h["title_lines"]))
    bul = "".join(f'<div class=chk style="font-size:32px;padding:7px 0"><i></i>{_t(b)}</div>' for b in h.get("bullets", [])[:3])
    p1 = f"""<div class=bg style="background-image:url({bg})"></div><div class=fade></div>{logo}
<div style="position:absolute;left:56px;top:150px;width:760px"><h1 style="font-size:60px;white-space:nowrap">{lines}</h1><div style="margin-top:22px;width:480px">{bul}</div></div>"""
    d = req["diagram"]
    n = len(d["items"])
    cols = "".join(f"""<div style="flex:1;display:flex;flex-direction:column;align-items:center;gap:14px">
<div style="width:220px;height:220px;border-radius:50%;background:#fff6ec;display:flex;align-items:center;justify-content:center">
<img src="{_uri(work / f'icon{i}.png')}" style="width:200px;height:200px;object-fit:contain"></div>
<div class=pill>{_t(it['label'])}</div><div style="font-size:23px;color:#4a556f;text-align:center;line-height:1.45">{_t(it.get('note', ''))}</div></div>"""
                   for i, it in enumerate(d["items"]))
    p2 = f"""<div class=bg style="background-image:url({bg});filter:blur(6px);transform:scale(1.05)"></div><div class=soft></div>{logo}
<div style="position:absolute;left:0;right:0;top:118px;text-align:center"><h1 style="font-size:58px">{_t(d['heading_a'])}<span class=o>{_t(d['heading_b'])}</span></h1></div>
<div style="position:absolute;left:50px;right:50px;top:220px;display:flex;gap:{20 if n > 3 else 40}px">{cols}</div>"""
    c = req["checklist"]
    items = "".join(f'<div class=chk style="font-size:32px;padding:10px 0"><i></i>{_t(x)}</div>' for x in c["items"][:6])
    p3 = f"""<div class=bg style="background-image:url({bg});filter:blur(4px);transform:scale(1.05)"></div><div class=soft style="background:rgba(255,255,255,.55)"></div>{logo}
<div class=card style="position:absolute;left:150px;right:150px;top:110px;bottom:34px;padding:26px 54px">
<h1 style="font-size:50px">{_t(c['heading_a'])}<span class=o>{_t(c['heading_b'])}</span></h1><div style="margin-top:12px">{items}</div>
<div style="font-size:19px;color:#6b7590;margin-top:10px">{_t(c.get('note', '※一般的な確認項目です。くわしくは専門家にご確認ください。'))}</div></div>"""
    return {"1_header": p1, "2_diagram": p2, "3_checklist": p3}


def compose(req, work, out):
    async def run():
        async with async_playwright() as p:
            b = await p.chromium.launch()
            pg = await b.new_page(viewport={"width": 1280, "height": 670}, device_scale_factor=1.2)
            for name, body in pages(req, work).items():
                await pg.set_content(f"<html><head><style>{CSS}</style></head><body>{body}</body></html>")
                await pg.wait_for_timeout(400)
                await pg.screenshot(path=str(out / f"{name}.png"))
            await b.close()
    asyncio.run(run())
