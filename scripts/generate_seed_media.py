"""Genera las imagenes semilla de PetFood de forma local y determinista con Pillow.

Uso:
    uv run python scripts/generate_seed_media.py

Crea las fotos ilustradas de los 10 productos y las imagenes de marca usadas por
la web (portada y detalle de beneficios). No requiere conexion a Internet.
"""

from __future__ import annotations

import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SEED_DIR = ROOT / "apps" / "api" / "petfood_api" / "assets" / "seed_media"
PRODUCTS_DIR = SEED_DIR / "products"
BRAND_DIR = SEED_DIR / "brand"

FONT_CANDIDATES = {
    "bold": [
        r"C:\Windows\Fonts\segoeuib.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ],
    "regular": [r"C:\Windows\Fonts\segoeui.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"],
    "emoji": [
        r"C:\Windows\Fonts\seguiemj.ttf",
        "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf",
    ],
}

TEAL_DARK = (11, 74, 78)
TEAL = (15, 118, 110)
AQUA = (20, 184, 166)
MINT = (204, 251, 241)
ORANGE = (249, 115, 22)
CREAM = (255, 251, 245)
INK = (16, 56, 60)

PRODUCTS: list[dict[str, object]] = [
    {
        "slug": "adulto-premium-res-4kg",
        "title": ["Adulto", "Premium", "Res 4 kg"],
        "emoji": "🐶",
        "body": (15, 118, 110),
        "body_dark": (11, 74, 78),
        "accent": ORANGE,
        "bg": ((214, 245, 240), (255, 252, 245)),
        "style": "bag",
    },
    {
        "slug": "cachorro-pollo-arroz-2kg",
        "title": ["Cachorro", "Pollo y Arroz", "2 kg"],
        "emoji": "🐕",
        "body": (56, 189, 248),
        "body_dark": (3, 105, 161),
        "accent": (251, 146, 60),
        "bg": ((219, 243, 252), (255, 252, 245)),
        "style": "bag",
    },
    {
        "slug": "gato-adulto-salmon-3kg",
        "title": ["Gato Adulto", "Salmón", "3 kg"],
        "emoji": "🐱",
        "body": (13, 148, 136),
        "body_dark": (17, 94, 89),
        "accent": (251, 113, 133),
        "bg": ((214, 244, 240), (255, 246, 244)),
        "style": "bag",
    },
    {
        "slug": "gato-esterilizado-pollo-1-5kg",
        "title": ["Gato", "Esterilizado", "1.5 kg"],
        "emoji": "🐈",
        "body": (52, 211, 153),
        "body_dark": (6, 95, 70),
        "accent": (250, 204, 21),
        "bg": ((224, 248, 236), (255, 252, 245)),
        "style": "bag",
    },
    {
        "slug": "snacks-dentales-perro-180g",
        "title": ["Snacks", "Dentales", "180 g"],
        "emoji": "🦴",
        "body": (249, 115, 22),
        "body_dark": (154, 52, 18),
        "accent": (20, 184, 166),
        "bg": ((255, 237, 213), (255, 252, 245)),
        "style": "pouch",
    },
    {
        "slug": "atun-liofilizado-gatos-50g",
        "title": ["Atún", "Liofilizado", "50 g"],
        "emoji": "🐟",
        "body": (20, 184, 166),
        "body_dark": (15, 118, 110),
        "accent": (251, 113, 133),
        "bg": ((209, 250, 244), (255, 247, 243)),
        "style": "pouch",
    },
    {
        "slug": "alimento-peces-tropicales-100g",
        "title": ["Peces", "Tropicales", "100 g"],
        "emoji": "🐠",
        "body": (14, 165, 233),
        "body_dark": (12, 74, 110),
        "accent": (250, 204, 21),
        "bg": ((207, 240, 254), (240, 253, 250)),
        "style": "jar",
    },
    {
        "slug": "mezcla-aves-cantoras-500g",
        "title": ["Aves", "Cantorras", "500 g"],
        "emoji": "🐦",
        "body": (56, 189, 248),
        "body_dark": (21, 94, 117),
        "accent": (250, 204, 21),
        "bg": ((219, 243, 252), (255, 252, 245)),
        "style": "bag",
    },
    {
        "slug": "bloques-roedores-400g",
        "title": ["Roedores", "Bloques", "400 g"],
        "emoji": "🐹",
        "body": (132, 204, 22),
        "body_dark": (63, 98, 18),
        "accent": (249, 115, 22),
        "bg": ((236, 252, 203), (255, 252, 245)),
        "style": "pouch",
    },
    {
        "slug": "pate-pavo-gato-85g",
        "title": ["Paté", "de Pavo", "85 g"],
        "emoji": "🦃",
        "body": (15, 118, 110),
        "body_dark": (11, 74, 78),
        "accent": (251, 146, 60),
        "bg": ((214, 245, 240), (255, 248, 243)),
        "style": "pouch",
    },
]


def _font(kind: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in FONT_CANDIDATES[kind]:
        if os.path.isfile(candidate):
            try:
                return ImageFont.truetype(candidate, size)
            except OSError:
                continue
    return ImageFont.load_default()


def _gradient(
    size: tuple[int, int], top: tuple[int, int, int], bottom: tuple[int, int, int]
) -> Image.Image:
    width, height = size
    image = Image.new("RGB", size, top)
    pixels = image.load()
    for y in range(height):
        ratio = y / max(height - 1, 1)
        color = tuple(round(top[i] + (bottom[i] - top[i]) * ratio) for i in range(3))
        for x in range(width):
            pixels[x, y] = color  # type: ignore[index]
    return image


def _soft_circle(
    base: Image.Image,
    box: tuple[int, int, int, int],
    color: tuple[int, int, int],
    alpha: int = 70,
    blur: int = 0,
) -> None:
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    draw.ellipse(box, fill=(*color, alpha))
    if blur:
        layer = layer.filter(ImageFilter.GaussianBlur(blur))
    base.alpha_composite(layer)


def _draw_emoji(base: Image.Image, emoji: str, center: tuple[int, int], size: int) -> None:
    font = _font("emoji", size)
    layer = Image.new("RGBA", (size * 2, size * 2), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    try:
        bbox = draw.textbbox((0, 0), emoji, font=font, embedded_color=True)
        width, height = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text(
            ((layer.width - width) // 2 - bbox[0], (layer.height - height) // 2 - bbox[1]),
            emoji,
            font=font,
            embedded_color=True,
        )
    except Exception:  # pragma: no cover - fallback si la fuente no soporta color
        font = _font("bold", size)
        draw.text((size // 2, size // 2), emoji, font=font, fill=INK)
    layer = layer.resize((size, size), Image.Resampling.LANCZOS)
    base.alpha_composite(layer, (center[0] - size // 2, center[1] - size // 2))


def _draw_centered_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    center_x: int,
    y: int,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    fill: tuple[int, int, int],
) -> None:
    bbox = draw.textbbox((0, 0), text, font=font)
    width = bbox[2] - bbox[0]
    draw.text((center_x - width / 2, y), text, font=font, fill=fill)


def _rounded(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    radius: int,
    fill: tuple[int, ...],
    outline: tuple[int, ...] | None = None,
    width: int = 1,
) -> None:
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def _draw_package(base: Image.Image, spec: dict[str, object]) -> None:
    draw = ImageDraw.Draw(base)
    style = spec["style"]
    body = spec["body"]
    body_dark = spec["body_dark"]
    accent = spec["accent"]
    title: list[str] = spec["title"]  # type: ignore[assignment]

    center_x = 450

    # Sombra de piso
    shadow = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse((220, 760, 680, 830), fill=(11, 74, 78, 70))
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))
    base.alpha_composite(shadow)

    if style == "jar":
        left, right, top, bottom = 285, 615, 205, 790
        _rounded(draw, (left - 14, top - 46, right + 14, top + 34), 26, body_dark)
        _rounded(draw, (left, top + 10, right, bottom), 54, body)
        _rounded(draw, (left + 22, top + 60, right - 22, bottom - 42), 36, CREAM)
        # peces decorativos
        _soft_circle(base, (left - 70, top + 150, left + 30, top + 250), accent, alpha=130)
        _soft_circle(
            base, (right - 30, top + 260, right + 70, top + 360), (255, 255, 255), alpha=150
        )
        draw = ImageDraw.Draw(base)
        emoji_center = (center_x, top + 175)
        title_top = top + 268
        title_font_size = 50
        label_box = (left + 22, top + 60, right - 22, bottom - 42)
    elif style == "pouch":
        left, right, top, bottom = 270, 630, 170, 790
        _rounded(draw, (left, top, right, bottom), 46, body)
        # sello superior y muescas
        _rounded(draw, (left + 24, top - 26, right - 24, top + 18), 16, body_dark)
        draw.line([(left + 36, top + 42), (right - 36, top + 42)], fill=(255, 255, 255), width=3)
        _rounded(draw, (left + 34, top + 72, right - 34, bottom - 64), 30, CREAM)
        # franja inferior de color
        _rounded(draw, (left + 60, bottom - 46, right - 60, bottom - 22), 12, accent)
        emoji_center = (center_x, top + 196)
        title_top = top + 286
        title_font_size = 50
        label_box = (left + 34, top + 72, right - 34, bottom - 64)
    else:  # bag
        left, right, top, bottom = 255, 645, 160, 790
        # gusset superior
        draw.polygon(
            [(left + 26, top + 6), (right - 26, top + 6), (right, top + 92), (left, top + 92)],
            fill=body_dark,
        )
        _rounded(draw, (left, top + 78, right, bottom), 42, body)
        draw.line([(left + 46, top + 130), (right - 46, top + 130)], fill=(255, 255, 255), width=3)
        _rounded(draw, (left + 40, top + 156, right - 40, bottom - 78), 28, CREAM)
        _rounded(draw, (left + 66, bottom - 58, right - 66, bottom - 34), 12, accent)
        emoji_center = (center_x, top + 280)
        title_top = top + 372
        title_font_size = 52
        label_box = (left + 40, top + 156, right - 40, bottom - 78)

    draw = ImageDraw.Draw(base)
    # Marca en el empaque
    _draw_centered_text(draw, "petfood", center_x, label_box[1] + 22, _font("bold", 28), TEAL)

    # Emoji del producto
    _draw_emoji(base, str(spec["emoji"]), emoji_center, 168)

    # Titulo en el empaque
    draw = ImageDraw.Draw(base)
    y = title_top
    for index, line in enumerate(title):
        if index == 2:
            font = _font("bold", 34)
            color = body_dark
        else:
            font = _font("bold", title_font_size)
            color = INK
        _draw_centered_text(draw, line, center_x, y, font, color)
        y += 58 if index < 2 else 0

    # Destellos
    _soft_circle(base, (left - 60, top + 40, left + 20, top + 120), (255, 255, 255), alpha=180)
    _soft_circle(base, (right - 30, bottom - 150, right + 50, bottom - 70), accent, alpha=110)


def render_product(spec: dict[str, object]) -> Path:
    size = (900, 900)
    top, bottom = spec["bg"]  # type: ignore[misc]
    base = _gradient(size, top, bottom).convert("RGBA")
    accent = spec["accent"]
    body = spec["body"]

    # Fondo decorativo
    _soft_circle(base, (-120, -140, 360, 340), AQUA, alpha=46, blur=6)
    _soft_circle(base, (600, 560, 1060, 1020), accent, alpha=42, blur=10)
    _soft_circle(base, (660, 40, 860, 240), (255, 255, 255), alpha=130, blur=4)

    # Puntos de marca
    draw = ImageDraw.Draw(base)
    for offset_x, offset_y, radius, color in (
        (110, 690, 13, accent),
        (150, 742, 8, AQUA),
        (770, 150, 10, accent),
        (805, 196, 6, AQUA),
    ):
        draw.ellipse(
            (offset_x - radius, offset_y - radius, offset_x + radius, offset_y + radius),
            fill=(*color, 150),  # type: ignore[misc]
        )

    _draw_package(base, spec)

    # Etiqueta de categoria flotante
    draw = ImageDraw.Draw(base)
    pill_text = "Alimento" if spec["style"] != "pouch" else "Premio"
    if spec["slug"] == "pate-pavo-gato-85g":
        pill_text = "Comida húmeda"
    font = _font("bold", 26)
    bbox = draw.textbbox((0, 0), pill_text, font=font)
    pill_width = bbox[2] - bbox[0] + 46
    pill_box = (450 - pill_width // 2, 70, 450 + pill_width // 2, 122)
    _rounded(draw, pill_box, 26, (*CREAM, 235), outline=(*body, 255), width=2)
    _draw_centered_text(draw, pill_text, 450, 79, font, body)  # type: ignore[arg-type]

    target = PRODUCTS_DIR / f"{spec['slug']}.jpg"
    target.parent.mkdir(parents=True, exist_ok=True)
    base.convert("RGB").save(target, format="JPEG", quality=90, optimize=True, progressive=True)
    return target


def render_brand() -> None:
    BRAND_DIR.mkdir(parents=True, exist_ok=True)

    # Portada principal (1600x900): lado izquierdo despejado para el texto de la web.
    hero = _gradient((1600, 900), (6, 78, 82), (13, 148, 136)).convert("RGBA")
    _soft_circle(hero, (820, -160, 1540, 560), (45, 212, 191), alpha=95, blur=10)
    _soft_circle(hero, (1040, 420, 1780, 1160), (255, 255, 255), alpha=42, blur=14)
    _soft_circle(hero, (700, 620, 980, 900), ORANGE, alpha=70, blur=18)
    _soft_circle(hero, (80, 520, 520, 960), (20, 184, 166), alpha=55, blur=24)

    # Tarjeta blanca a la derecha con mascotas
    card = Image.new("RGBA", hero.size, (0, 0, 0, 0))
    draw_card = ImageDraw.Draw(card)
    _rounded(draw_card, (930, 150, 1490, 760), 72, (255, 251, 245, 235))
    hero.alpha_composite(card)
    _draw_emoji(hero, "🐶", (1210, 360), 330)
    _draw_emoji(hero, "🐱", (1100, 570), 240)
    _draw_emoji(hero, "🐾", (1360, 640), 150)

    draw = ImageDraw.Draw(hero)
    # Puntos decorativos
    for cx, cy, radius, color in (
        (880, 120, 12, ORANGE),
        (1540, 820, 16, MINT),
        (850, 800, 8, MINT),
    ):
        draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=(*color, 200))  # type: ignore[misc]

    hero.convert("RGB").save(
        BRAND_DIR / "hero-pets.jpg", format="JPEG", quality=90, optimize=True, progressive=True
    )

    # Pieza cuadrada para la seccion "beneficios" (600x600)
    treat = _gradient((800, 800), (255, 247, 237), (204, 251, 241)).convert("RGBA")
    _soft_circle(treat, (-100, 420, 420, 940), ORANGE, alpha=60, blur=20)
    _soft_circle(treat, (480, -120, 960, 360), AQUA, alpha=60, blur=14)
    _draw_emoji(treat, "🐶", (400, 400), 380)
    _draw_emoji(treat, "🦴", (620, 580), 180)
    _draw_emoji(treat, "🐾", (170, 650), 120)
    treat.convert("RGB").save(
        BRAND_DIR / "dog-treat.jpg", format="JPEG", quality=90, optimize=True, progressive=True
    )


def render_favicon() -> None:
    """Favicon e icono de la marca (paw sobre degradado teal)."""
    for size, name in ((64, "favicon.png"), (192, "icon-192.png"), (512, "icon-512.png")):
        img = _gradient((size, size), TEAL, AQUA).convert("RGBA")
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).rounded_rectangle(
            (0, 0, size - 1, size - 1), radius=size // 5, fill=255
        )
        img.putalpha(mask)
        _draw_emoji(img, "🐾", (size // 2, size // 2), int(size * 0.62))
        target = BRAND_DIR / name
        img.save(target, format="PNG", optimize=True)


def main() -> None:
    for spec in PRODUCTS:
        path = render_product(spec)
        print(f"Producto: {path.relative_to(ROOT)}")
    render_brand()
    render_favicon()
    print(f"Marca: {BRAND_DIR.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
