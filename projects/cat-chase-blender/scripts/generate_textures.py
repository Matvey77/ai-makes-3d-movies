"""Generate crisp 2K anti-aliased PBR and graphic textures for cat-chase-blender.

Uses 2x supersampling with Pillow LANCZOS downscale and local Cyrillic fonts
from cat-chase-video/assets/fonts/ so every sign, face, medallion, and tile map
renders razor-sharp in Blender 5.3 EEVEE 1080p.
"""

import math
import os
import random
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "textures")
FONT_DIR = os.path.join(os.path.dirname(ROOT), "cat-chase-video", "assets", "fonts")
os.makedirs(OUT_DIR, exist_ok=True)


def load_font(filename: str, size: int):
    for p in (
        os.path.join(FONT_DIR, filename),
        os.path.join(r"C:\Windows\Fonts", filename),
        r"C:\Windows\Fonts\georgia.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf",
    ):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                continue
    return ImageFont.load_default()


def vertical_gradient(w: int, h: int, stops):
    """Create RGB vertical gradient from list of (t, (r,g,b))."""
    img = Image.new("RGB", (w, h))
    px = img.load()
    for y in range(h):
        t = y / max(1, h - 1)
        c = stops[-1][1]
        for i in range(len(stops) - 1):
            t0, c0 = stops[i]
            t1, c1 = stops[i + 1]
            if t0 <= t <= t1:
                u = (t - t0) / max(1e-6, t1 - t0)
                c = tuple(int(c0[k] + (c1[k] - c0[k]) * u) for k in range(3))
                break
        for x in range(w):
            px[x, y] = c
    return img


def radial_glow(img: Image.Image, cx: float, cy: float, radius: float, rgb, max_alpha: float):
    """Soft radial blush/glow composited onto RGBA image."""
    w, h = img.size
    x0 = max(0, int(cx - radius))
    x1 = min(w, int(cx + radius) + 1)
    y0 = max(0, int(cy - radius))
    y1 = min(h, int(cy + radius) + 1)
    overlay = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
    px = overlay.load()
    r2 = radius * radius
    for yy in range(y0, y1):
        dy = yy - cy
        for xx in range(x0, x1):
            dx = xx - cx
            d2 = dx * dx + dy * dy
            if d2 < r2:
                u = 1.0 - math.sqrt(d2) / radius
                a = int(255 * max_alpha * (u * u))
                px[xx - x0, yy - y0] = (rgb[0], rgb[1], rgb[2], a)
    img.alpha_composite(overlay, (x0, y0))


def save_ss(img: Image.Image, name: str, scale: int = 2):
    if scale > 1:
        img = img.resize((img.width // scale, img.height // scale), Image.Resampling.LANCZOS)
    path = os.path.join(OUT_DIR, name)
    img.save(path, "PNG")
    print(f"  wrote {name} ({img.width}x{img.height})")


def make_cat_head_mask():
    # Spherical map where u=0.5 faces +X (front nose), v=1 top, v=0 chin
    w, h = 2048, 1024
    img = vertical_gradient(
        w, h,
        [(0.0, (7, 118, 224)), (0.45, (2, 92, 196)), (0.85, (1, 75, 168)), (1.0, (1, 60, 140))],
    ).convert("RGBA")
    draw = ImageDraw.Draw(img)

    # White lower cat-muzzle mask rising softly around front cheeks (centered at u=0.5)
    pts = []
    steps = 160
    for i in range(steps + 1):
        u = i / steps
        # Distance from front center u=0.5
        d = abs(u - 0.5) * 2.0  # 0 at nose, 1 at back of head
        # White mask peaks near front muzzle & cheeks, dips low around back of head
        cheek = math.exp(-((d - 0.16) / 0.15) ** 2) * 0.14
        muzzle = math.exp(-(d / 0.24) ** 2) * 0.11
        y_norm = 0.78 - cheek - muzzle - 0.04 * math.exp(-(d / 0.55) ** 2)
        if d > 0.56:
            y_norm = 0.78 + 0.14 * min(1.0, (d - 0.56) / 0.35)
        pts.append((u * w, y_norm * h))
    poly = [(0, h)] + pts + [(w, h)]

    mask = Image.new("L", (w, h), 0)
    mdraw = ImageDraw.Draw(mask)
    mdraw.polygon(poly, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(radius=3))

    white_grad = vertical_gradient(
        w, h,
        [(0.0, (248, 250, 253)), (0.65, (238, 242, 247)), (1.0, (222, 228, 236))],
    ).convert("RGBA")
    img.paste(white_grad, (0, 0), mask)

    # Subtle cute pink blush spots on front white cheeks
    radial_glow(img, w * 0.405, h * 0.62, 62, (245, 130, 148), 0.24)
    radial_glow(img, w * 0.595, h * 0.62, 62, (245, 130, 148), 0.24)

    # Cute smiling cat ":3" mouth right below nose (u=0.5)
    draw = ImageDraw.Draw(img)
    mw = 7
    col = (34, 42, 54, 230)
    # Center vertical philtrum
    draw.line([(w * 0.5, h * 0.625), (w * 0.5, h * 0.665)], fill=col, width=mw)
    # Left & right smile curves
    draw.arc([w * 0.468, h * 0.635, w * 0.500, h * 0.680], start=15, end=170, fill=col, width=mw)
    draw.arc([w * 0.500, h * 0.635, w * 0.532, h * 0.680], start=10, end=165, fill=col, width=mw)

    save_ss(img.convert("RGB"), "cat_head_mask.png", scale=2)


def make_cat_eye(side: int, filename: str):
    s = 1024
    img = Image.new("RGBA", (s, s), (226, 231, 238, 255))
    draw = ImageDraw.Draw(img)
    cx, cy = s // 2, s // 2

    # Dark glossy eye iris
    draw.ellipse([cx - 455, cy - 455, cx + 455, cy + 455], fill=(28, 30, 36, 255))
    # Subtle deep blue-brown inner iris ring
    radial_glow(img, cx, cy + 40, 410, (44, 58, 86), 0.55)
    draw.ellipse([cx - 290, cy - 290, cx + 290, cy + 290], fill=(14, 15, 19, 255))

    # Crisp kawaii catchlights
    hx = cx - 155 if side < 0 else cx + 155
    draw.ellipse([hx - 102, cy - 220, hx + 102, cy - 20], fill=(248, 251, 255, 245))
    hx2 = cx + 130 if side < 0 else cx - 130
    draw.ellipse([hx2 - 42, cy + 120, hx2 + 42, cy + 204], fill=(230, 242, 255, 190))

    save_ss(img.convert("RGB"), filename, scale=2)


def make_speaker_grill():
    s = 1024
    col = Image.new("RGBA", (s, s), (26, 30, 38, 255))
    emit = Image.new("RGBA", (s, s), (0, 0, 0, 255))
    dc = ImageDraw.Draw(col)
    de = ImageDraw.Draw(emit)
    cx, cy = s // 2, s // 2

    dc.ellipse([cx - 486, cy - 486, cx + 486, cy + 486], outline=(56, 66, 82, 255), width=26)

    segments = 12
    r_in, r_out = 216, 420
    half_ang = (math.pi / segments) * 0.64
    for i in range(segments):
        a0 = (i / segments) * math.tau
        pts = []
        for k in range(13):
            a = a0 - half_ang + (2 * half_ang) * (k / 12)
            pts.append((cx + math.cos(a) * r_out, cy + math.sin(a) * r_out))
        for k in range(12, -1, -1):
            a = a0 - half_ang + (2 * half_ang) * (k / 12)
            pts.append((cx + math.cos(a) * r_in, cy + math.sin(a) * r_in))
        dc.polygon(pts, fill=(22, 134, 255, 255))
        de.polygon(pts, fill=(32, 175, 255, 255))

    # Thin outer glowing cyan accent ring
    de.ellipse([cx - 450, cy - 450, cx + 450, cy + 450], outline=(40, 195, 255, 255), width=14)
    dc.ellipse([cx - 450, cy - 450, cx + 450, cy + 450], outline=(80, 200, 255, 255), width=14)

    # Center pearl speaker cap with acoustic holes
    dc.ellipse([cx - 172, cy - 172, cx + 172, cy + 172], fill=(214, 220, 228, 255), outline=(36, 42, 52, 255), width=16)
    for dx, dy in [(-48, -36), (48, -36), (-48, 36), (48, 36), (0, -68), (0, 68), (0, 0)]:
        dc.ellipse([cx + dx - 17, cy + dy - 17, cx + dx + 17, cy + dy + 17], fill=(40, 46, 56, 255))

    save_ss(col.convert("RGB"), "led_grill_albedo.png", scale=2)
    save_ss(emit.convert("RGB"), "led_grill_emit.png", scale=2)


def make_medallion_and_badge():
    # Chest medallion
    w, h = 512, 640
    img = Image.new("RGB", (w, h), (238, 242, 247))
    d = ImageDraw.Draw(img)
    d.ellipse([48, 52, w - 48, h - 52], outline=(38, 110, 170), width=20)
    d.ellipse([104, 140, w - 104, h - 140], outline=(28, 96, 156), width=14)
    f = load_font("seguibl.ttf", 190)
    d.text((w // 2, h // 2), "S", fill=(32, 108, 172), font=f, anchor="mm")
    save_ss(img, "chest_medallion.png", scale=2)

    # Nose oval badge
    w, h = 1024, 680
    img = vertical_gradient(w, h, [(0.0, (224, 230, 238)), (0.55, (196, 205, 216)), (1.0, (172, 182, 196))])
    d = ImageDraw.Draw(img)
    d.ellipse([36, 32, w - 36, h - 32], outline=(40, 48, 60), width=22)
    d.ellipse([524, 192, 748, 440], fill=(184, 86, 146), outline=(44, 34, 52), width=12)
    d.ellipse([586, 276, 616, 306], fill=(28, 24, 34))
    d.ellipse([650, 276, 680, 306], fill=(28, 24, 34))
    f2 = load_font("seguibl.ttf", 156)
    d.text((344, 305), "CAT", fill=(46, 58, 78), font=f2, anchor="mm")
    d.arc([180, 360, 840, 520], start=12, end=168, fill=(56, 168, 142), width=18)
    save_ss(img, "nose_badge.png", scale=2)


def make_wheel_cap():
    s = 1024
    col = Image.new("RGB", (s, s), (236, 240, 245))
    bump = Image.new("L", (s, s), 220)
    dc = ImageDraw.Draw(col)
    db = ImageDraw.Draw(bump)
    cx, cy = s // 2, s // 2

    dc.ellipse([cx - 480, cy - 480, cx + 480, cy + 480], fill=(32, 36, 42))
    dc.ellipse([cx - 442, cy - 442, cx + 442, cy + 442], outline=(234, 238, 244), width=22)

    r_hub = 108
    for i in range(6):
        a = (i / 6) * math.tau + 0.18
        tx, ty = cx + math.cos(a) * r_hub, cy + math.sin(a) * r_hub
        dx, dy = -math.sin(a), math.cos(a)
        p0 = (tx - dx * 70, ty - dy * 70)
        p1 = (tx + dx * 430, ty + dy * 430)
        dc.line([p0, p1], fill=(238, 242, 247), width=28)
        db.line([p0, p1], fill=64, width=28)

    # Outer clip clean ring
    dc.ellipse([cx - 442, cy - 442, cx + 442, cy + 442], outline=(234, 238, 244), width=26)
    dc.ellipse([cx - 492, cy - 492, cx + 492, cy + 492], outline=(32, 36, 42), width=42)
    dc.ellipse([cx - 98, cy - 98, cx + 98, cy + 98], fill=(38, 44, 52), outline=(238, 242, 247), width=22)
    dc.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], fill=(118, 126, 138))

    save_ss(col, "wheel_cap.png", scale=2)
    save_ss(bump, "wheel_cap_bump.png", scale=2)


def make_diamond_plate():
    s = 512
    bump = Image.new("L", (s, s), 64)
    rough = Image.new("L", (s, s), 92)
    db = ImageDraw.Draw(bump)
    dr = ImageDraw.Draw(rough)
    step = 64
    for gy in range(8):
        for gx in range(8):
            cx = gx * step + step // 2
            cy = gy * step + step // 2
            ang = math.pi / 4 if (gx + gy) % 2 == 0 else -math.pi / 4
            ca, sa = math.cos(ang), math.sin(ang)
            pts = []
            for k in range(16):
                t = (k / 16) * math.tau
                lx, ly = math.cos(t) * 22, math.sin(t) * 6.5
                pts.append((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca))
            db.polygon(pts, fill=244)
            dr.polygon(pts, fill=34)
    save_ss(bump, "diamond_plate_bump.png", scale=2)
    save_ss(rough, "diamond_plate_rough.png", scale=2)


def make_boy_clothes():
    # White T-shirt with crisp front graphic centered at u=0.5
    s = 1024
    img = Image.new("RGB", (s, s), (242, 244, 247))
    d = ImageDraw.Draw(img)
    cx, cy = s // 2, 460
    # Orange basketball graphic
    bx, by = cx + 18, cy - 52
    d.ellipse([bx - 72, by - 72, bx + 72, by + 72], fill=(238, 122, 42), outline=(36, 30, 28), width=7)
    d.line([(bx - 72, by), (bx + 72, by)], fill=(36, 30, 28), width=5)
    d.line([(bx, by - 72), (bx, by + 72)], fill=(36, 30, 28), width=5)
    d.arc([bx - 56, by - 64, bx + 20, by + 64], start=-70, end=70, fill=(36, 30, 28), width=5)
    # Stylized dark jersey character block below basketball
    d.rounded_rectangle([cx - 88, cy + 16, cx + 92, cy + 190], radius=34, fill=(30, 35, 45))
    d.ellipse([cx - 40, cy + 44, cx + 56, cy + 140], fill=(244, 246, 250))
    d.rectangle([cx - 50, cy + 198, cx + 50, cy + 216], fill=(210, 62, 56))
    save_ss(img, "boy_tshirt.png", scale=2)

    # Left sleeve swoosh logo
    s2 = 512
    sl = Image.new("RGB", (s2, s2), (242, 244, 247))
    ds = ImageDraw.Draw(sl)
    ds.polygon([(205, 388), (242, 412), (326, 372), (254, 396), (232, 378)], fill=(28, 31, 38))
    save_ss(sl, "boy_sleeve.png", scale=2)

    # Sneaker upper
    w, h = 512, 256
    sn = Image.new("RGB", (w, h), (78, 156, 142))
    dn = ImageDraw.Draw(sn)
    dn.rectangle([0, 164, w, h], fill=(76, 194, 173))
    pts1 = [(40, 184), (150, 124), (240, 196), (360, 118), (440, 100), (496, 164)]
    dn.line(pts1, fill=(216, 226, 70), width=18, joint="curve")
    pts2 = [(60, 200), (165, 144), (255, 210), (376, 134)]
    dn.line(pts2, fill=(44, 56, 68), width=10, joint="curve")
    save_ss(sn, "sneaker_upper.png", scale=2)


def make_boy_face(mood: str, filename: str):
    # Explicit spherical map: u=0.5 faces +X (nose), v=1 top, v=0 chin
    s = 2048
    img = vertical_gradient(
        s, s,
        [(0.0, (232, 182, 146)), (0.45, (226, 171, 134)), (0.85, (214, 156, 118)), (1.0, (200, 142, 106))],
    ).convert("RGBA")

    # Warm cheeks
    blush = 0.30 if mood == "gleeful" else 0.18
    radial_glow(img, s * 0.425, s * 0.57, 110, (238, 112, 98), blush)
    radial_glow(img, s * 0.575, s * 0.57, 110, (238, 112, 98), blush)

    d = ImageDraw.Draw(img)

    # Choppy dark bangs along upper forehead (keep clean around sides/back covered by 3D hair)
    bang_pts = [(0, 0), (s, 0), (s, int(s * 0.36))]
    for x in range(s, -1, -36):
        dx = (x - s * 0.5) / (s * 0.34)
        arch = (dx * dx) * 38 if abs(dx) < 1.2 else 55
        jitter = ((x * 13) % 34) - 17
        bang_pts.append((x, int(s * 0.375 - arch + jitter)))
        bang_pts.append((x - 18, int(s * 0.348 - arch)))
    bang_pts.append((0, int(s * 0.36)))
    d.polygon(bang_pts, fill=(28, 24, 22, 255))

    # Eyebrows (bold Pixar readability across all shots)
    bc = (32, 22, 18, 255)
    bw = 28
    if mood == "shocked":
        d.arc([720, 745, 925, 880], start=200, end=340, fill=bc, width=bw)
        d.arc([1123, 745, 1328, 880], start=200, end=340, fill=bc, width=bw)
    elif mood == "smug":
        d.line([(730, 868), (830, 845), (928, 864)], fill=bc, width=bw, joint="curve")
        d.line([(1120, 846), (1218, 815), (1318, 842)], fill=bc, width=bw, joint="curve")
    else:
        d.arc([720, 800, 925, 920], start=205, end=335, fill=bc, width=bw)
        d.arc([1123, 800, 1328, 920], start=205, end=335, fill=bc, width=bw)

    # Eyes (bigger & higher contrast for hero close-ups and tracking shots)
    for ex in (826, 1222):
        ey = 990
        if mood == "shocked":
            d.ellipse([ex - 96, ey - 86, ex + 96, ey + 86], fill=(255, 255, 255, 255), outline=(30, 20, 18, 255), width=14)
            d.ellipse([ex - 26, ey - 36, ex + 44, ey + 34], fill=(22, 16, 14, 255))
            d.ellipse([ex - 12, ey - 22, ex + 10, ey], fill=(255, 255, 255, 255))
        else:
            ry = 72 if mood == "gleeful" else 56
            d.ellipse([ex - 92, ey - ry, ex + 92, ey + ry], fill=(252, 250, 248, 255))
            ix = ex + (16 if mood == "smug" else 6)
            d.ellipse([ix - 52, ey - 52, ix + 52, ey + 52], fill=(24, 18, 15, 255))
            d.ellipse([ix - 28, ey - 30, ix + 4, ey + 2], fill=(255, 255, 255, 255))
            d.arc([ex - 98, ey - ry - 6, ex + 98, ey + ry + 12], start=195, end=345, fill=(30, 20, 16, 255), width=18)

    # Mouth
    if mood == "shocked":
        d.ellipse([936, 1212, 1112, 1418], fill=(108, 36, 44, 255), outline=(172, 84, 78, 255), width=16)
    elif mood == "smug":
        d.arc([880, 1195, 1170, 1345], start=15, end=155, fill=(126, 54, 52, 255), width=22)
    else:
        # Huge ecstatic chase grin with bright white teeth & tongue cleanly INSIDE mouth!
        d.chord([856, 1175, 1192, 1425], start=0, end=180, fill=(122, 40, 48, 255))
        d.rounded_rectangle([896, 1302, 1152, 1344], radius=12, fill=(254, 252, 250, 255))
        d.ellipse([948, 1362, 1100, 1416], fill=(232, 106, 118, 255))
        d.arc([856, 1175, 1192, 1425], start=0, end=180, fill=(156, 66, 64, 255), width=14)
        d.line([(858, 1300), (1190, 1300)], fill=(156, 66, 64, 255), width=12)

    save_ss(img.convert("RGB"), filename, scale=2)


def make_mom_face(mood: str, filename: str):
    s = 2048
    img = vertical_gradient(
        s, s,
        [(0.0, (238, 194, 162)), (0.5, (232, 182, 148)), (1.0, (216, 160, 126))],
    ).convert("RGBA")

    # Flushed angry/panting cheeks
    radial_glow(img, s * 0.415, s * 0.565, 145, (238, 66, 72), 0.44 if mood == "angry" else 0.36)
    radial_glow(img, s * 0.585, s * 0.565, 145, (238, 66, 72), 0.44 if mood == "angry" else 0.36)

    d = ImageDraw.Draw(img)

    # Dark chestnut swept hairline
    d.polygon(
        [(0, 0), (s, 0), (s, int(s * 0.34)), (int(s * 0.65), int(s * 0.315)),
         (int(s * 0.50), int(s * 0.345)), (int(s * 0.35), int(s * 0.315)), (0, int(s * 0.34))],
        fill=(44, 30, 24, 255),
    )

    # Expressive eyebrows (bold Pixar cartoon readability)
    bc = (32, 20, 16, 255)
    bw = 38
    if mood == "angry":
        # Fierce cartoon V brows
        d.line([(688, 792), (962, 916)], fill=bc, width=bw)
        d.line([(1360, 792), (1086, 916)], fill=bc, width=bw)
    else:
        # Exhausted raised inner brows
        d.line([(718, 908), (942, 842)], fill=bc, width=bw)
        d.line([(1330, 908), (1106, 842)], fill=bc, width=bw)

    # Eyes (larger & more expressive)
    for ex in (816, 1232):
        ey = 1004
        ry = 72 if mood == "angry" else 44
        d.ellipse([ex - 92, ey - ry, ex + 92, ey + ry], fill=(255, 255, 255, 255))
        pr = 42 if mood == "angry" else 34
        d.ellipse([ex - pr, ey - pr, ex + pr, ey + pr], fill=(24, 17, 15, 255))
        d.ellipse([ex - 20, ey - 24, ex + 8, ey + 4], fill=(255, 255, 255, 255))
        if mood == "angry":
            slope = 30 if ex < s // 2 else -30
            d.line([(ex - 100, ey - 54 - slope), (ex + 100, ey - 54 + slope)], fill=(26, 18, 15, 255), width=22)
        else:
            d.arc([ex - 96, ey - 48, ex + 96, ey + 28], start=195, end=345, fill=(26, 18, 15, 255), width=18)

    # Mouth
    if mood == "angry":
        d.chord([832, 1180, 1216, 1468], start=0, end=180, fill=(116, 26, 36, 255))
        d.rounded_rectangle([886, 1326, 1162, 1368], radius=12, fill=(255, 255, 255, 255))
        d.rounded_rectangle([920, 1412, 1128, 1446], radius=10, fill=(255, 255, 255, 255))
        d.arc([832, 1180, 1216, 1468], start=0, end=180, fill=(214, 58, 76, 255), width=22)
        d.line([(836, 1324), (1212, 1324)], fill=(214, 58, 76, 255), width=18)
    else:
        d.ellipse([936, 1262, 1112, 1384], fill=(122, 40, 50, 255), outline=(208, 70, 86, 255), width=18)

    save_ss(img.convert("RGB"), filename, scale=2)


def make_anger_vein():
    s = 512
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = s // 2, s // 2

    def draw_arms(color, width):
        for i in range(4):
            ang = i * (math.pi / 2)
            ca, sa = math.cos(ang), math.sin(ang)
            pts = []
            # Quadratic bezier from (44, -152) via (44, -44) to (152, -44)
            p0, p1, p2 = (44, -152), (44, -44), (152, -44)
            for k in range(25):
                t = k / 24
                mt = 1 - t
                lx = mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0]
                ly = mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]
                rx = cx + lx * ca - ly * sa
                ry = cy + lx * sa + ly * ca
                pts.append((rx, ry))
            d.line(pts, fill=color, width=width, joint="curve")
            for p in (pts[0], pts[-1]):
                r = width // 2
                d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=color)

    draw_arms((22, 18, 22, 255), 68)
    draw_arms((255, 44, 56, 255), 40)
    save_ss(img, "anger_vein.png", scale=2)


def make_mall_tiles():
    s = 2048
    grid = 8
    cell = s // grid
    col = Image.new("RGB", (s, s), (238, 230, 214))
    rough = Image.new("L", (s, s), 22)   # Glossy porcelain tile (~0.086 roughness -> mirror reflections!)
    bump = Image.new("L", (s, s), 235)
    dc = ImageDraw.Draw(col)
    dr = ImageDraw.Draw(rough)
    db = ImageDraw.Draw(bump)

    rng = random.Random(77)
    for ty in range(grid):
        for tx in range(grid):
            is_beige = ty in (2, 5)
            shift = ((tx * 11 + ty * 17) % 7) - 3
            if is_beige:
                base = (212 + shift, 192 + shift, 160 + shift)
                rval = 20
            else:
                base = (240 + shift, 232 + shift, 216 + shift)
                rval = 12
            x0, y0 = tx * cell, ty * cell
            dc.rectangle([x0, y0, x0 + cell, y0 + cell], fill=base)
            dr.rectangle([x0, y0, x0 + cell, y0 + cell], fill=rval + rng.randint(-3, 3))

            # Subtle marble/porcelain veining inside each tile
            for _ in range(3):
                vx0 = x0 + rng.randint(20, cell - 20)
                vy0 = y0 + rng.randint(20, cell - 20)
                vx1 = vx0 + rng.randint(-90, 90)
                vy1 = vy0 + rng.randint(-90, 90)
                vc = tuple(max(0, c - 6) for c in base)
                dc.line([(vx0, vy0), (vx1, vy1)], fill=vc, width=4)

    # Crisp recessed grout lines (higher roughness + depressed bump!)
    for i in range(grid + 1):
        p = i * cell
        dc.line([(p, 0), (p, s)], fill=(166, 156, 142), width=6)
        dc.line([(0, p), (s, p)], fill=(166, 156, 142), width=6)
        dr.line([(p, 0), (p, s)], fill=215, width=10)
        dr.line([(0, p), (s, p)], fill=215, width=10)
        db.line([(p, 0), (p, s)], fill=70, width=8)
        db.line([(0, p), (s, p)], fill=70, width=8)

    save_ss(col, "mall_tiles_albedo.png", scale=2)
    save_ss(rough, "mall_tiles_roughness.png", scale=2)
    save_ss(bump, "mall_tiles_bump.png", scale=2)


def make_mall_graphics():
    # COACH illuminated fascia sign (transparent PNG for crisp backlit letters)
    w, h = 2048, 512
    coach = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dc = ImageDraw.Draw(coach)
    f_serif = load_font("georgiab.ttf", 260)
    dc.text((w // 2, h // 2 + 8), "C O A C H", fill=(255, 252, 245, 255), font=f_serif, anchor="mm")
    save_ss(coach, "coach_sign.png", scale=2)

    # White mall promo kiosk front
    w, h = 1024, 640
    ki = Image.new("RGB", (w, h), (244, 242, 238))
    dk = ImageDraw.Draw(ki)
    dk.rectangle([0, 0, w, 58], fill=(208, 60, 74))
    dk.rounded_rectangle([108, 178, 344, 480], radius=24, outline=(206, 86, 96), width=18)
    tshirt_poly = [
        (500, 148), (620, 124), (712, 148), (836, 264), (764, 340),
        (732, 308), (732, 536), (480, 536), (480, 308), (444, 340), (376, 264),
    ]
    dk.polygon(tshirt_poly, outline=(206, 86, 96), width=18)
    dk.ellipse([580, 300, 692, 412], fill=(238, 198, 72))
    save_ss(ki, "kiosk_front.png", scale=2)

    # Slanted promo board
    w, h = 512, 768
    pb = Image.new("RGB", (w, h), (244, 241, 236))
    dp = ImageDraw.Draw(pb)
    dp.rectangle([32, 32, w - 32, 140], fill=(206, 82, 92))
    f_pb = load_font("seguibl.ttf", 52)
    dp.text((w // 2, 86), "SALE -50%", fill=(255, 255, 255), font=f_pb, anchor="mm")
    for i in range(6):
        y = 188 + i * 84
        c = (212, 134, 138) if i % 2 == 0 else (186, 190, 196)
        dp.rounded_rectangle([48, y, w - 48, y + 52], radius=10, fill=c)
    save_ss(pb, "promo_board.png", scale=2)

    # Yellow A-frame wet floor sign: "ОСТОРОЖНО! МОКРЫЙ ПОЛ!"
    w, h = 1024, 1536
    wf = Image.new("RGB", (w, h), (246, 200, 26))
    dw = ImageDraw.Draw(wf)
    dw.rectangle([46, 46, w - 46, h - 46], outline=(24, 26, 30), width=36)

    tri = [(512, 210), (840, 790), (184, 790)]
    dw.polygon(tri, fill=(255, 226, 82), outline=(24, 26, 30), width=36)

    # Slipping stick figure inside triangle
    dw.ellipse([424, 416, 520, 512], fill=(24, 26, 30))
    dw.line([(492, 520), (552, 652)], fill=(24, 26, 30), width=36)
    dw.line([(508, 552), (384, 608)], fill=(24, 26, 30), width=34)
    dw.line([(516, 564), (636, 528)], fill=(24, 26, 30), width=34)
    dw.line([(552, 652), (424, 732)], fill=(24, 26, 30), width=36)
    dw.line([(552, 652), (668, 712)], fill=(24, 26, 30), width=36)

    f_warn = load_font("seguibl.ttf", 104)
    f_big = load_font("seguibl.ttf", 128)
    dw.text((w // 2, 968), "ОСТОРОЖНО!", fill=(20, 22, 26), font=f_warn, anchor="mm")
    dw.text((w // 2, 1148), "МОКРЫЙ", fill=(208, 30, 38), font=f_big, anchor="mm")
    dw.text((w // 2, 1300), "ПОЛ!", fill=(208, 30, 38), font=f_big, anchor="mm")
    save_ss(wf, "wet_floor_sign.png", scale=2)


def main():
    print("Generating crisp 2K textures in:", OUT_DIR)
    make_cat_head_mask()
    make_cat_eye(-1, "cat_eye_L.png")
    make_cat_eye(1, "cat_eye_R.png")
    make_speaker_grill()
    make_medallion_and_badge()
    make_wheel_cap()
    make_diamond_plate()
    make_boy_clothes()
    make_boy_face("smug", "boy_face_smug.png")
    make_boy_face("shocked", "boy_face_shocked.png")
    make_boy_face("gleeful", "boy_face_gleeful.png")
    make_mom_face("angry", "mom_face_angry.png")
    make_mom_face("exhausted", "mom_face_exhausted.png")
    make_anger_vein()
    make_mall_tiles()
    make_mall_graphics()
    print("Done generating all textures!")


if __name__ == "__main__":
    main()
