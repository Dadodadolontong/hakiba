"""
Pillow-based fallback graphic compositor.
Creates a 1080×1080 PNG when Canva API is unavailable.
"""
import asyncio
import logging
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

logger = logging.getLogger(__name__)

BRAND_COLOR = (79, 70, 229)      # #4F46E5 — indigo
BG_COLOR = (255, 255, 255)
DARK = (30, 30, 30)
GRAY = (120, 120, 120)
LIGHT_GRAY = (230, 230, 230)
BADGE_BG = (240, 240, 245)

SIZE = (1080, 1080)


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size)
    except Exception:
        try:
            return ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", size)
        except Exception:
            return ImageFont.load_default()


def _font_regular(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", size)
    except Exception:
        try:
            return ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", size)
        except Exception:
            return ImageFont.load_default()


def _wrap_text(text: str, max_chars: int = 32) -> list[str]:
    words = text.split()
    lines, current = [], ""
    for w in words:
        if len(current) + len(w) + 1 <= max_chars:
            current = (current + " " + w).strip()
        else:
            if current:
                lines.append(current)
            current = w
    if current:
        lines.append(current)
    return lines[:4]  # max 4 lines


async def pillow_fallback(
    template_name: str,
    data_fields: dict,
    output_path: str,
) -> str:
    """Generate a 1080×1080 PNG. Returns output_path."""
    def _draw():
        img = Image.new("RGB", SIZE, BG_COLOR)
        draw = ImageDraw.Draw(img)

        # Brand color strip at top
        draw.rectangle([(0, 0), (1080, 120)], fill=BRAND_COLOR)

        # Brand handle in strip
        handle_font = _font(32)
        draw.text((40, 44), "@hakiba.id", font=handle_font, fill=(255, 255, 255))

        # Product image placeholder (light gray box)
        photo_url = data_fields.get("product_image", "")
        if photo_url and Path(photo_url).exists():
            try:
                product_img = Image.open(photo_url).convert("RGB")
                product_img = product_img.resize((480, 480))
                img.paste(product_img, (300, 150))
            except Exception:
                draw.rectangle([(200, 150), (880, 620)], fill=LIGHT_GRAY)
                draw.text((480, 380), "[ product ]", font=_font_regular(28), fill=GRAY, anchor="mm")
        else:
            draw.rectangle([(200, 150), (880, 620)], fill=LIGHT_GRAY)
            draw.text((540, 385), "[ product photo ]", font=_font_regular(28), fill=GRAY, anchor="mm")

        # Headline
        headline = str(data_fields.get("headline", ""))[:60]
        lines = _wrap_text(headline, 28)
        y = 650
        hl_font = _font(54)
        for line in lines:
            draw.text((540, y), line, font=hl_font, fill=DARK, anchor="mm")
            y += 66

        # Subtext
        subtext = str(data_fields.get("subtext", ""))[:100]
        sub_lines = _wrap_text(subtext, 42)
        sub_font = _font_regular(32)
        y = max(y + 10, 820)
        for line in sub_lines:
            draw.text((540, y), line, font=sub_font, fill=GRAY, anchor="mm")
            y += 42

        # Price badge (bottom-right)
        price = str(data_fields.get("price", ""))
        if price:
            p_font = _font(36)
            draw.rounded_rectangle([(820, 990), (1060, 1050)], radius=12, fill=BRAND_COLOR)
            draw.text((940, 1020), price, font=p_font, fill=(255, 255, 255), anchor="mm")

        # CTA badge (bottom-left)
        cta = str(data_fields.get("cta", ""))[:30]
        if cta:
            c_font = _font_regular(28)
            draw.rounded_rectangle([(20, 992), (360, 1048)], radius=12, fill=BADGE_BG)
            draw.text((190, 1020), cta, font=c_font, fill=DARK, anchor="mm")

        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        img.save(output_path, "PNG")
        logger.info("Pillow fallback saved: %s", output_path)
        return output_path

    return await asyncio.to_thread(_draw)
