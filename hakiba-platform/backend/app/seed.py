import logging
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.brand import Brand
from app.models.product import Product, PostGoal, ProductStatus

logger = logging.getLogger(__name__)

HAKIBA_BRAND = {
    "name": "Hakiba",
    "handle": "hakiba.id",
    "tone": "casual",
    "language_mix": "mix",
    "target_audience": "Young professional women 22-32, urban Indonesia (Jakarta, Bandung, Surabaya)",
    "voice_config": {
        "tone": "casual and practical",
        "language": "mix Bahasa Indonesia + natural English",
        "forbidden_phrases": [
            "produk berkualitas tinggi",
            "segera order",
            "terbaik",
            "termurah",
        ],
        "good_examples": [
            "Seharian meeting, lunch di luar, balik malem — tetap rapi.",
            "Muat semua, gak muat ribet. That is the point.",
            "Sage green yang bikin outfit lo naik level tanpa effort.",
        ],
        "resonant_hooks": [],
        "proven_ctas": [],
        "proven_angles": [],
        "top_hashtags": [
            "#hakiba",
            "#hakibaid",
            "#totebag",
            "#totebagindonesia",
            "#taskantor",
            "#everydaybag",
            "#localbrandindo",
        ],
    },
}

ALANA_PRODUCT = {
    "name": "Tote Mini Alana",
    "color": "Sage Green / Cream",
    "material": "Canvas body with vegan leather strap",
    "price": 285000,
    "notes": "Muat laptop 13 inch, ada inner pocket kecil, bisa shoulder atau handheld",
    "post_goal": PostGoal.sell,
    "status": ProductStatus.active,
}


async def seed_initial_data(session: AsyncSession) -> None:
    # Only seed if brands table is empty
    result = await session.execute(select(Brand).limit(1))
    if result.scalar_one_or_none() is not None:
        return

    logger.info("Seeding initial Hakiba brand + product...")

    brand = Brand(**HAKIBA_BRAND)
    session.add(brand)
    await session.flush()

    product = Product(brand_id=brand.id, **ALANA_PRODUCT)
    session.add(product)
    await session.commit()

    logger.info("Seed complete — brand id=%d, product id=%d", brand.id, product.id)
