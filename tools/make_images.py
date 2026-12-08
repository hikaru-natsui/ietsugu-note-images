"""requests/<date>.json から note 用の画像3枚を作る（GitHub Actions で実行）。
1) 背景写真・アイコンを OpenAI 画像生成で作る（文字なし）
2) 文字・ロゴを HTML で重ねて PNG にする（日本語の文字崩れを防ぐ）
"""
import base64, io, json, os, pathlib, sys, urllib.error, urllib.request
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
LOGO_SRC = "https://assets.st-note.com/production/uploads/images/329361711/rectangle_large_type_2_b105b66b28553d22f4439992e111ddee.png"
LOGO_BOX = (30, 15, 430, 135)
STYLE = ("Bright, warm, airy Japanese home interior photograph, soft natural daylight from a window, "
         "white and light wood tones, plants, calm and reassuring mood, photorealistic, shallow depth of field. "
         "Absolutely no text, no letters, no numbers, no logos, no people's faces.")
API = "https://api.openai.com/v1/images/generations"


MODELS = [m for m in [os.environ.get("IMAGE_MODEL"), "gpt-image-2.6-flare", "gpt-image-2.5-flare", "gpt-image-2"] if m]


def gen(prompt, size, quality, background=None):
    """モデル名の変更（旧モデルの終了）や透明背景の非対応に備えて、順に試す"""
    last = None
    for model in MODELS:
        for bgopt in ([background, None] if background else [None]):
            body = {"model": model, "prompt": prompt, "size": size, "quality": quality, "n": 1}
            if bgopt:
                body["background"] = bgopt
            req = urllib.request.Request(API, data=json.dumps(body).encode(), headers={
                "Authorization": "Bearer " + os.environ["OPENAI_API_KEY"], "Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=300) as r:
                    d = json.load(r)
                print(f"generated with {model} background={bgopt}", flush=True)
                return base64.b64decode(d["data"][0]["b64_json"])
            except urllib.error.HTTPError as e:
                msg = " ".join(e.read().decode("utf-8", "replace").split())[:600]
                print(f"::warning::OpenAI API error {e.code} ({model}, background={bgopt}): {msg}", flush=True)
                last = e
                if e.code not in (400, 404):
                    raise
    raise last


def logo_png(out):
    with urllib.request.urlopen(LOGO_SRC, timeout=60) as r:
        im = Image.open(io.BytesIO(r.read())).convert("RGBA").crop(LOGO_BOX)
    px = im.load()
    for y in range(im.size[1]):
        for x in range(im.size[0]):
            r_, g, b, a = px[x, y]
            if r_ > 235 and g > 235 and b > 235:
                px[x, y] = (255, 255, 255, 0)
    im.save(out)


def main(date):
    req = json.loads((ROOT / "requests" / f"{date}.json").read_text(encoding="utf-8"))
    out = ROOT / "images" / date
    work = ROOT / ".work" / date
    out.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    logo_png(work / "logo.png")
    q = req.get("quality", "medium")
    # 背景（見出し画像用。左側は白く抜けて文字を載せる）
    bg = work / "bg.png"
    bg.write_bytes(gen(f"{req['bg_scene']}. {STYLE} Composition: the left 55% of the frame is a soft, bright, "
                       "almost white out-of-focus area suitable for overlaying text; the main subject is on the right.",
                       "1536x1024", q))
    # アイコン（図解用。透明背景）
    for i, item in enumerate(req["diagram"]["items"]):
        p = work / f"icon{i}.png"
        p.write_bytes(gen(f"A single cute, soft 3D-rendered icon of {item['icon']}, glossy clay style, warm pastel colors "
                          "with navy and orange accents, centered, isolated, no text, no letters.", "1024x1024", q, "transparent"))
    from compose import compose
    compose(req, work, out)
    print("done", sorted(x.name for x in out.iterdir()))


if __name__ == "__main__":
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    main(sys.argv[1])
