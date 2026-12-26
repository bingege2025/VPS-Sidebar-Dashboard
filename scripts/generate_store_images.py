#!/usr/bin/env python3
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
W, H = 1280, 800

FONT_REG = "/System/Library/Fonts/Supplemental/Arial.ttf"
FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"


def font(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)


def text_size(draw, text, fnt):
    box = draw.textbbox((0, 0), text, font=fnt)
    return box[2] - box[0], box[3] - box[1]


def rounded(draw, box, radius, fill, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def shadow_card(img, box, radius=14, fill=(255, 255, 255), outline=(219, 226, 237)):
    draw = ImageDraw.Draw(img, "RGBA")
    x1, y1, x2, y2 = box
    for i, alpha in enumerate([18, 14, 10, 7, 4]):
        pad = (i + 1) * 4
        draw.rounded_rectangle((x1 - pad, y1 + pad, x2 + pad, y2 + pad), radius + pad, fill=(29, 41, 57, alpha))
    draw.rounded_rectangle(box, radius, fill=fill, outline=outline, width=1)


def line(draw, xy, fill=(214, 222, 234), width=1):
    draw.line(xy, fill=fill, width=width)


def label(draw, x, y, text, fill=(37, 99, 235), bg=(232, 240, 255)):
    f = font(15, True)
    tw, th = text_size(draw, text, f)
    rounded(draw, (x, y, x + tw + 24, y + 30), 15, bg)
    draw.text((x + 12, y + 7), text, font=f, fill=fill)
    return x + tw + 24


def draw_window(img, box, title="VPS Dashboard", dark=False):
    draw = ImageDraw.Draw(img, "RGBA")
    fill = (255, 255, 255) if not dark else (28, 32, 40)
    outline = (210, 220, 235) if not dark else (58, 68, 84)
    shadow_card(img, box, 18, fill=fill, outline=outline)
    x1, y1, x2, y2 = box
    bar = (246, 249, 253) if not dark else (36, 42, 53)
    draw.rounded_rectangle((x1, y1, x2, y1 + 54), 18, fill=bar)
    draw.rectangle((x1, y1 + 36, x2, y1 + 54), fill=bar)
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        draw.ellipse((x1 + 20 + i * 20, y1 + 20, x1 + 31 + i * 20, y1 + 31), fill=c)
    draw.text((x1 + 88, y1 + 18), title, font=font(17, True), fill=(16, 24, 40) if not dark else (232, 236, 244))


def draw_sidebar(draw, x, y, w, h, active=0):
    rounded(draw, (x, y, x + w, y + h), 10, (248, 250, 252), (226, 232, 240))
    draw.text((x + 18, y + 18), "Servers", font=font(15, True), fill=(15, 23, 42))
    names = ["prod-east", "client-panel", "backup-node", "staging-eu", "do-ams"]
    providers = ["AWS EC2", "SolusVM 2", "Proxmox", "VirtFusion", "DigitalOcean"]
    for i, name in enumerate(names):
        yy = y + 55 + i * 58
        bg = (230, 240, 255) if i == active else (255, 255, 255)
        bd = (96, 165, 250) if i == active else (226, 232, 240)
        rounded(draw, (x + 14, yy, x + w - 14, yy + 46), 8, bg, bd)
        rounded(draw, (x + 26, yy + 12, x + 48, yy + 34), 6, (37, 99, 235))
        draw.text((x + 58, yy + 10), name, font=font(13, True), fill=(30, 41, 59))
        draw.text((x + 58, yy + 27), providers[i], font=font(11), fill=(100, 116, 139))


def draw_status_dashboard(draw, x, y, w, h):
    rounded(draw, (x, y, x + w, y + h), 12, (255, 255, 255), (226, 232, 240))
    draw.text((x + 24, y + 22), "Live VPS overview", font=font(24, True), fill=(15, 23, 42))
    cards = [
        ("Online", "7", (22, 163, 74)),
        ("Warnings", "1", (217, 119, 6)),
        ("Providers", "6", (37, 99, 235)),
    ]
    for i, (k, v, c) in enumerate(cards):
        cx = x + 24 + i * 115
        rounded(draw, (cx, y + 70, cx + 100, y + 138), 10, (248, 250, 252), (226, 232, 240))
        draw.text((cx + 16, y + 84), v, font=font(28, True), fill=c)
        draw.text((cx + 16, y + 116), k, font=font(12), fill=(100, 116, 139))
    yy = y + 170
    rows = [
        ("prod-east", "AWS EC2", "Running", "2 vCPU / 4 GB", (22, 163, 74)),
        ("client-panel", "SolusVM 2", "Online", "86 GB traffic", (22, 163, 74)),
        ("backup-node", "Proxmox", "Needs review", "Expires soon", (217, 119, 6)),
        ("do-ams", "DigitalOcean", "Running", "ams3", (22, 163, 74)),
    ]
    for i, row in enumerate(rows):
        ry = yy + i * 54
        rounded(draw, (x + 24, ry, x + w - 24, ry + 42), 8, (248, 250, 252), (226, 232, 240))
        draw.text((x + 42, ry + 12), row[0], font=font(14, True), fill=(30, 41, 59))
        draw.text((x + 165, ry + 12), row[1], font=font(13), fill=(71, 85, 105))
        draw.ellipse((x + 300, ry + 15, x + 312, ry + 27), fill=row[4])
        draw.text((x + 320, ry + 12), row[2], font=font(13, True), fill=(30, 41, 59))


def draw_provider_grid(draw, x, y):
    providers = [
        ("SolusVM v1", "Key + Hash"),
        ("SolusVM 2", "Token"),
        ("AWS EC2", "Region + Keys"),
        ("Lightsail", "Region + Keys"),
        ("VirtFusion", "URL + Token"),
        ("Virtualizor", "Key + Pass"),
        ("Proxmox", "Host + Token"),
        ("Hetzner", "API Token"),
        ("DigitalOcean", "API Token"),
    ]
    for i, (name, meta) in enumerate(providers):
        col, row = i % 3, i // 3
        bx, by = x + col * 214, y + row * 92
        rounded(draw, (bx, by, bx + 190, by + 68), 10, (255, 255, 255), (219, 226, 237))
        rounded(draw, (bx + 16, by + 16, bx + 48, by + 48), 8, (232, 240, 255))
        draw.text((bx + 60, by + 15), name, font=font(14, True), fill=(15, 23, 42))
        draw.text((bx + 60, by + 36), meta, font=font(12), fill=(100, 116, 139))


def draw_config_form(draw, x, y, modal=False):
    rounded(draw, (x, y, x + 470, y + 492), 12, (255, 255, 255), (226, 232, 240))
    draw.text((x + 26, y + 26), "Add Server", font=font(22, True), fill=(15, 23, 42))
    provider_cards = [
        ("SolusVM v1", "Key + Hash"),
        ("SolusVM 2", "Token"),
        ("AWS EC2", "Region + Keys"),
        ("Virtualizor", "Key + Pass"),
    ]
    for i, (name, meta) in enumerate(provider_cards):
        col, row = i % 2, i // 2
        bx, by = x + 26 + col * 214, y + 68 + row * 78
        rounded(draw, (bx, by, bx + 194, by + 58), 9, (255, 255, 255), (147, 197, 253) if name == "AWS EC2" else (219, 226, 237))
        rounded(draw, (bx + 14, by + 13, bx + 46, by + 45), 8, (232, 240, 255))
        draw.text((bx + 58, by + 13), name, font=font(13, True), fill=(15, 23, 42))
        draw.text((bx + 58, by + 33), meta, font=font(11), fill=(100, 116, 139))
    fields = [
        ("Server Alias", "production-node"),
        ("AWS Region", "ap-northeast-2"),
        ("Access Key ID", "••••••••••••••••"),
    ]
    fy = y + 248
    for label_text, value in fields:
        draw.text((x + 26, fy), label_text, font=font(12, True), fill=(51, 65, 85))
        rounded(draw, (x + 26, fy + 18, x + 444, fy + 48), 7, (255, 255, 255), (203, 213, 225))
        draw.text((x + 40, fy + 26), value, font=font(13), fill=(30, 41, 59))
        fy += 56
    rounded(draw, (x + 26, y + 424, x + 140, y + 458), 8, (37, 99, 235))
    draw.text((x + 44, y + 433), "Save Settings", font=font(13, True), fill=(255, 255, 255))
    rounded(draw, (x + 150, y + 424, x + 280, y + 458), 8, (75, 85, 99))
    draw.text((x + 169, y + 433), "Test Connection", font=font(13, True), fill=(255, 255, 255))
    draw.text((x + 26, y + 472), "Need help setting this up?", font=font(12), fill=(100, 116, 139))
    draw.text((x + 188, y + 472), "Tell me what's blocking you →", font=font(12, True), fill=(37, 99, 235))
    if modal:
        rounded(draw, (x + 115, y + 128, x + 430, y + 385), 14, (255, 255, 255), (203, 213, 225), 1)
        draw.text((x + 143, y + 154), "What's stopping you?", font=font(22, True), fill=(15, 23, 42))
        reasons = [
            "I can't find my API credentials",
            "I don't know what to enter here",
            "Provider/panel looks different",
            "This setup is too complicated",
        ]
        for i, r in enumerate(reasons):
            ry = y + 198 + i * 40
            rounded(draw, (x + 143, ry, x + 402, ry + 30), 7, (248, 250, 252), (226, 232, 240))
            draw.text((x + 155, ry + 8), r, font=font(12), fill=(30, 41, 59))


def draw_batch_panel(draw, x, y):
    rounded(draw, (x, y, x + 430, y + 492), 12, (31, 36, 46), (58, 68, 84))
    draw.text((x + 24, y + 22), "Batch operations", font=font(24, True), fill=(241, 245, 249))
    draw.text((x + 24, y + 58), "Select servers and act in one pass.", font=font(15), fill=(148, 163, 184))
    rows = [("prod-east", True), ("client-panel", True), ("backup-node", False), ("staging-eu", True)]
    for i, (name, checked) in enumerate(rows):
        ry = y + 104 + i * 58
        rounded(draw, (x + 24, ry, x + 406, ry + 44), 8, (39, 45, 57), (71, 85, 105))
        rounded(draw, (x + 42, ry + 13, x + 60, ry + 31), 4, (37, 99, 235) if checked else (31, 36, 46), (96, 116, 139))
        if checked:
            draw.line((x + 46, ry + 22, x + 51, ry + 27, x + 57, ry + 17), fill=(255, 255, 255), width=2)
        draw.text((x + 76, ry + 13), name, font=font(14, True), fill=(226, 232, 240))
    buttons = [("Refresh", (37, 99, 235)), ("Reboot", (217, 119, 6)), ("Shutdown", (220, 38, 38))]
    for i, (name, c) in enumerate(buttons):
        bx = x + 24 + i * 126
        rounded(draw, (bx, y + 372, bx + 110, y + 412), 8, c)
        draw.text((bx + 25, y + 384), name, font=font(13, True), fill=(255, 255, 255))


def draw_privacy_panel(draw, x, y):
    rounded(draw, (x, y, x + 470, y + 492), 12, (255, 255, 255), (226, 232, 240))
    draw.text((x + 26, y + 26), "Privacy-first by default", font=font(24, True), fill=(15, 23, 42))
    items = [
        ("Local Chrome storage", "Credentials stay in the browser."),
        ("No app backend", "GA4 only receives anonymous events."),
        ("Privacy mode", "Hide IPs and server names on screen."),
        ("Safe export warning", "Config exports are clearly marked private."),
    ]
    for i, (title, desc) in enumerate(items):
        yy = y + 88 + i * 78
        rounded(draw, (x + 26, yy, x + 444, yy + 58), 10, (248, 250, 252), (226, 232, 240))
        draw.ellipse((x + 44, yy + 18, x + 66, yy + 40), fill=(187, 247, 208))
        draw.line((x + 49, yy + 29, x + 54, yy + 35, x + 62, yy + 22), fill=(22, 163, 74), width=3)
        draw.text((x + 82, yy + 13), title, font=font(15, True), fill=(30, 41, 59))
        draw.text((x + 82, yy + 34), desc, font=font(12), fill=(100, 116, 139))


def base():
    img = Image.new("RGB", (W, H), (246, 249, 253))
    draw = ImageDraw.Draw(img, "RGBA")
    for i in range(H):
        r = 246 - int(i * 10 / H)
        g = 249 - int(i * 12 / H)
        b = 253
        draw.line((0, i, W, i), fill=(r, g, b))
    return img, draw


def title_block(draw, x, y, eyebrow, title, subtitle):
    label(draw, x, y, eyebrow)
    draw.multiline_text((x, y + 48), title, font=font(48, True), fill=(15, 23, 42), spacing=4)
    title_lines = title.count("\n") + 1
    subtitle_y = y + 48 + title_lines * 58 + 16
    draw.multiline_text((x, subtitle_y), subtitle, font=font(22), fill=(71, 85, 105), spacing=4)


def save(img, name):
    path = ROOT / name
    img.save(path, "PNG", optimize=True)
    print(path)


def shot_hero():
    img, draw = base()
    title_block(draw, 760, 120, "VPS DASHBOARD", "Manage VPS\nproviders in one\nChrome popup", "Check status, refresh servers,\nand keep credentials local.")
    draw_window(img, (70, 90, 705, 710), "VPS Dashboard")
    draw_sidebar(draw, 96, 160, 180, 390, 0)
    draw_status_dashboard(draw, 300, 160, 360, 390)
    label(draw, 760, 430, "LOCAL-FIRST")
    label(draw, 900, 430, "MULTI-PROVIDER")
    label(draw, 760, 474, "NO BACKEND")
    return img


def shot_providers():
    img, draw = base()
    title_block(draw, 820, 104, "PROVIDER COVERAGE", "From panels\nto cloud VPS", "SolusVM, Proxmox, VirtFusion,\nAWS, Hetzner, DigitalOcean and more.")
    draw_window(img, (60, 92, 760, 708), "VPS Dashboard · Config Center")
    draw.text((100, 168), "Choose your provider", font=font(24, True), fill=(15, 23, 42))
    draw_provider_grid(draw, 100, 222)
    rounded(draw, (100, 548, 720, 628), 12, (239, 246, 255), (147, 197, 253))
    draw.text((126, 570), "Provider-specific hints show which credentials and endpoint format are needed.", font=font(17), fill=(30, 64, 175))
    return img


def shot_batch():
    img, draw = base()
    title_block(draw, 740, 112, "OPERATIONS", "Bulk actions\nwithout panel\nhopping", "Refresh, reboot, boot, or shut down\nmultiple VPS entries from one place.")
    draw_window(img, (78, 92, 650, 710), "VPS Dashboard")
    draw_batch_panel(draw, 145, 158)
    return img


def shot_setup_feedback():
    img, draw = base()
    title_block(draw, 800, 104, "NEW SETUP FLOW", "Fewer dead ends\nwhile configuring", "Test the connection, save the server,\nor send one-click setup feedback.")
    draw_window(img, (60, 72, 748, 728), "VPS Dashboard · Config Center")
    draw_config_form(draw, 132, 132, modal=True)
    return img


def shot_privacy():
    img, draw = base()
    title_block(draw, 760, 108, "PRIVACY-FIRST", "Your API keys\nstay local", "The extension has no backend.\nAnalytics never includes credentials,\nIPs, hostnames, or server names.")
    draw_window(img, (70, 90, 705, 710), "VPS Dashboard")
    draw_privacy_panel(draw, 136, 158)
    return img


def small_promo():
    img = Image.new("RGB", (440, 280), (246, 249, 253))
    draw = ImageDraw.Draw(img, "RGBA")
    rounded(draw, (24, 24, 416, 256), 18, (255, 255, 255), (219, 226, 237))
    icon = ROOT / "icons" / "icon128.png"
    if icon.exists():
        im = Image.open(icon).convert("RGBA").resize((54, 54))
        img.paste(im, (48, 54), im)
    draw.text((122, 54), "VPS Dashboard", font=font(30, True), fill=(15, 23, 42))
    draw.text((122, 92), "Multi-provider VPS manager", font=font(15), fill=(71, 85, 105))
    for i, text in enumerate(["Local credentials", "Connection testing", "Batch operations"]):
        yy = 142 + i * 34
        draw.ellipse((54, yy + 3, 72, yy + 21), fill=(187, 247, 208))
        draw.line((58, yy + 12, 63, yy + 17, 70, yy + 6), fill=(22, 163, 74), width=2)
        draw.text((84, yy), text, font=font(16, True), fill=(30, 41, 59))
    return img


def main():
    assets = [
        ("chrome-store-hero-1280x800.png", shot_hero()),
        ("chrome-store-screenshot-2-multiple-providers-1280x800.png", shot_providers()),
        ("chrome-store-screenshot-3-batch-operations-1280x800.png", shot_batch()),
        ("chrome-store-screenshot-4-easy-configuration-1280x800.png", shot_setup_feedback()),
        ("chrome-store-screenshot-5-privacy-first-1280x800.png", shot_privacy()),
        ("chrome-store-promo-small-440x280.png", small_promo()),
    ]
    for name, img in assets:
        save(img, name)


if __name__ == "__main__":
    main()
