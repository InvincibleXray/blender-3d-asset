"""Code-generated procedural Japanese signboard & road decal textures (`sign_textures.py`).

Generates crisp 2D PNG plates in `./textures/` using Pillow + built-in Windows Yu Gothic Bold
so zero external image downloads are required.
"""

import os
from PIL import Image, ImageDraw, ImageFont

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(PROJECT_DIR, "textures")
FONT_PATH = r"C:\Windows\Fonts\YuGothB.ttc"
if not os.path.exists(FONT_PATH):
    FONT_PATH = r"C:\Windows\Fonts\msgothic.ttc"


def _font(size: int):
    return ImageFont.truetype(FONT_PATH, size)


def _draw_vertical_text(draw, text: str, cx: int, y_start: int, step: int, size: int, fill):
    fnt = _font(size)
    y = y_start
    for ch in text:
        bbox = draw.textbbox((0, 0), ch, font=fnt)
        w = bbox[2] - bbox[0]
        draw.text((cx - w // 2, y), ch, font=fnt, fill=fill)
        y += step


def generate_all() -> dict[str, str]:
    os.makedirs(TEX_DIR, exist_ok=True)
    paths: dict[str, str] = {}

    # 1. Marutoku Red Store Marquee (`特価市場 まる` / `MARUTOKU AVENUE MARKET 24H`)
    w, h = 1024, 256
    img = Image.new("RGB", (w, h), (186, 18, 16))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 198, w, h), fill=(26, 22, 20))
    d.rectangle((0, 194, w, 198), fill=(228, 178, 42))
    f_big = _font(118)
    txt = "特価市場 まる"
    bb = d.textbbox((0, 0), txt, font=f_big)
    d.text(((w - (bb[2] - bb[0])) // 2, 30), txt, font=f_big, fill=(246, 244, 238))
    f_sub = _font(28)
    sub = "MARUTOKU  AVENUE  MARKET  24H"
    bb2 = d.textbbox((0, 0), sub, font=f_sub)
    d.text(((w - (bb2[2] - bb2[0])) // 2, 212), sub, font=f_sub, fill=(238, 186, 48))
    p = os.path.join(TEX_DIR, "marutoku_marquee.png")
    img.save(p)
    paths["marutoku"] = p

    # 2. Overhead Bus Route Cantilever Sign (`専用 / 路線バス 7.30 - 9`)
    w, h = 512, 768
    img = Image.new("RGB", (w, h), (236, 238, 242))
    d = ImageDraw.Draw(img)
    d.rectangle((14, 14, w - 14, 380), fill=(18, 72, 164))
    d.rectangle((14, 14, w - 14, h - 14), outline=(228, 232, 238), width=8)
    # Minimal geometric bus pictogram
    d.rounded_rectangle((146, 54, 366, 214), radius=24, outline=(245, 248, 255), width=12)
    d.rectangle((176, 82, 336, 146), fill=(245, 248, 255))
    d.ellipse((178, 174, 210, 204), fill=(245, 248, 255))
    d.ellipse((302, 174, 334, 204), fill=(245, 248, 255))
    f_sen = _font(88)
    bb = d.textbbox((0, 0), "専用", font=f_sen)
    d.text(((w - (bb[2] - bb[0])) // 2, 248), "専用", font=f_sen, fill=(245, 248, 255))
    for li, line in enumerate(("路線バス", "通学通園バス", "通勤送迎バス", "7.30 - 9")):
        f_l = _font(54 if li in (0, 3) else 42)
        bb_l = d.textbbox((0, 0), line, font=f_l)
        d.text(((w - (bb_l[2] - bb_l[0])) // 2, 412 + li * 82), line, font=f_l, fill=(22, 24, 28))
    p = os.path.join(TEX_DIR, "bus_route_sign.png")
    img.save(p)
    paths["bus_route"] = p

    # 3. Yellow Vertical Blade Left (`質大黒`)
    w, h = 256, 1024
    img = Image.new("RGB", (w, h), (222, 176, 38))
    d = ImageDraw.Draw(img)
    d.rectangle((10, 10, w - 10, h - 10), outline=(112, 26, 20), width=8)
    _draw_vertical_text(d, "質大黒質屋", w // 2, 70, 180, 118, (88, 20, 16))
    p = os.path.join(TEX_DIR, "blade_yellow_left.png")
    img.save(p)
    paths["blade_yellow"] = p

    # 4. Blue Vertical Blade Left (`アオバ不動産`)
    img = Image.new("RGB", (w, h), (22, 68, 162))
    d = ImageDraw.Draw(img)
    d.rectangle((10, 10, w - 10, h - 10), outline=(218, 228, 246), width=6)
    _draw_vertical_text(d, "アオバ不動産", w // 2, 60, 152, 108, (242, 246, 252))
    p = os.path.join(TEX_DIR, "blade_blue_left.png")
    img.save(p)
    paths["blade_blue"] = p

    # 5. Cyan-Blue Vertical Blade (`カラオケ音色`)
    img = Image.new("RGB", (w, h), (24, 102, 168))
    d = ImageDraw.Draw(img)
    d.rectangle((10, 10, w - 10, h - 10), outline=(228, 242, 255), width=6)
    _draw_vertical_text(d, "カラオケ音色", w // 2, 60, 152, 106, (245, 250, 255))
    p = os.path.join(TEX_DIR, "blade_cyan.png")
    img.save(p)
    paths["blade_cyan"] = p

    # 6. Right Red Blade (`GYMCO`)
    img = Image.new("RGB", (w, h), (182, 24, 22))
    d = ImageDraw.Draw(img)
    d.rectangle((10, 10, w - 10, h - 10), outline=(245, 236, 220), width=6)
    _draw_vertical_text(d, "GYMCO", w // 2, 95, 168, 118, (248, 244, 238))
    p = os.path.join(TEX_DIR, "blade_red_gymco.png")
    img.save(p)
    paths["blade_red"] = p

    # 7. Right Gold Blade (`まんが`)
    img = Image.new("RGB", (w, h), (224, 164, 24))
    d = ImageDraw.Draw(img)
    d.rectangle((10, 10, w - 10, h - 10), outline=(38, 28, 16), width=6)
    _draw_vertical_text(d, "まんが喫茶", w // 2, 85, 168, 114, (28, 24, 20))
    p = os.path.join(TEX_DIR, "blade_gold.png")
    img.save(p)
    paths["blade_gold"] = p

    # 8. Right Black Blade (`BARNOCTE`)
    img = Image.new("RGB", (w, h), (24, 24, 28))
    d = ImageDraw.Draw(img)
    d.rectangle((10, 10, w - 10, h - 10), outline=(220, 174, 58), width=6)
    _draw_vertical_text(d, "BARNOCTE", w // 2, 55, 112, 88, (238, 196, 86))
    p = os.path.join(TEX_DIR, "blade_black.png")
    img.save(p)
    paths["blade_black"] = p

    # 8b. R02 Sleek Dark-Slate Curtain Tower Blade (`アベニュー歯科`)
    img = Image.new("RGB", (w, h), (34, 48, 44))
    d = ImageDraw.Draw(img)
    d.rectangle((10, 10, w - 10, h - 10), outline=(168, 182, 178), width=6)
    _draw_vertical_text(d, "アベニュー歯科", w // 2, 50, 132, 92, (236, 242, 240))
    p = os.path.join(TEX_DIR, "blade_r02_slate.png")
    img.save(p)
    paths["blade_r02_slate"] = p

    # 8c. Left Mid White/Navy Blade (`あおば薬局`)
    img = Image.new("RGB", (w, h), (234, 238, 244))
    d = ImageDraw.Draw(img)
    d.rectangle((10, 10, w - 10, h - 10), outline=(24, 62, 132), width=8)
    _draw_vertical_text(d, "あおば薬局", w // 2, 65, 168, 112, (22, 48, 106))
    p = os.path.join(TEX_DIR, "blade_left_white.png")
    img.save(p)
    paths["blade_left_white"] = p

    # 8d. Left Far Amber/Navy Blade (`炭火やきとり`)
    img = Image.new("RGB", (w, h), (218, 152, 46))
    d = ImageDraw.Draw(img)
    d.rectangle((10, 10, w - 10, h - 10), outline=(36, 26, 20), width=7)
    _draw_vertical_text(d, "炭火やきとり", w // 2, 55, 146, 104, (28, 22, 18))
    p = os.path.join(TEX_DIR, "blade_left_amber.png")
    img.save(p)
    paths["blade_left_amber"] = p

    # 8e. Right Far Slate/White Blade (`珈琲茶房`)
    img = Image.new("RGB", (w, h), (46, 62, 78))
    d = ImageDraw.Draw(img)
    d.rectangle((10, 10, w - 10, h - 10), outline=(228, 232, 238), width=6)
    _draw_vertical_text(d, "珈琲茶房", w // 2, 90, 210, 128, (242, 244, 248))
    p = os.path.join(TEX_DIR, "blade_right_slate.png")
    img.save(p)
    paths["blade_right_slate"] = p

    # 9. Mid-pole Yellow School Crossing Circle/Diamond Sign
    s = 512
    img = Image.new("RGB", (s, s), (228, 164, 18))
    d = ImageDraw.Draw(img)
    d.ellipse((16, 16, s - 16, s - 16), outline=(26, 24, 20), width=18)
    # Stylized walking figures silhouette
    d.ellipse((200, 128, 252, 180), fill=(26, 24, 20))
    d.polygon([(205, 192), (255, 192), (275, 310), (185, 310)], fill=(26, 24, 20))
    d.line([(208, 308), (176, 408)], fill=(26, 24, 20), width=22)
    d.line([(252, 308), (288, 408)], fill=(26, 24, 20), width=22)
    d.ellipse((288, 168, 326, 206), fill=(26, 24, 20))
    d.polygon([(286, 214), (328, 214), (336, 314), (278, 314)], fill=(26, 24, 20))
    d.line([(295, 312), (276, 408)], fill=(26, 24, 20), width=16)
    d.line([(322, 312), (344, 408)], fill=(26, 24, 20), width=16)
    p = os.path.join(TEX_DIR, "ped_circle_sign.png")
    img.save(p)
    paths["ped_sign"] = p

    # 10. Left Post White Vertical Sub-Sign (`通学路`)
    img = Image.new("RGB", (256, 512), (236, 238, 242))
    d = ImageDraw.Draw(img)
    d.rectangle((10, 10, 246, 502), outline=(28, 34, 44), width=8)
    _draw_vertical_text(d, "通学路", 128, 65, 132, 102, (22, 26, 34))
    p = os.path.join(TEX_DIR, "tsuugakuro_sign.png")
    img.save(p)
    paths["tsuugakuro"] = p

    return paths


if __name__ == "__main__":
    out = generate_all()
    print("GENERATED:", len(out))
