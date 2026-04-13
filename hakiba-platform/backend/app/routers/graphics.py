import time
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models.graphic import Graphic

router = APIRouter(prefix="/api/v1/graphics", tags=["graphics"])

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB


def _graphic_dict(g: Graphic) -> dict:
    return {
        "id": g.id,
        "brand_id": g.brand_id,
        "product_id": g.product_id,
        "campaign_id": g.campaign_id,
        "caption_variant": g.caption_variant,
        "image_prompt": g.image_prompt,
        "prompt_style": g.prompt_style,
        "format": g.format,
        "upload_url": g.upload_url,
        "upload_filename": g.upload_filename,
        "engine": g.engine,
        "status": g.status,
        "created_at": g.created_at,
        "updated_at": g.updated_at,
    }


@router.get("")
async def list_graphics(
    brand_id: int | None = None,
    campaign_id: int | None = None,
    status: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    q = select(Graphic)
    if brand_id is not None:
        q = q.where(Graphic.brand_id == brand_id)
    if campaign_id is not None:
        q = q.where(Graphic.campaign_id == campaign_id)
    if status is not None:
        q = q.where(Graphic.status == status)
    q = q.order_by(Graphic.created_at.desc())
    result = await db.execute(q)
    return [_graphic_dict(g) for g in result.scalars().all()]


@router.get("/{graphic_id}")
async def get_graphic(graphic_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Graphic).where(Graphic.id == graphic_id))
    graphic = result.scalar_one_or_none()
    if not graphic:
        raise HTTPException(404, "Graphic not found")
    return _graphic_dict(graphic)


@router.post("/{graphic_id}/upload")
async def upload_graphic_image(
    graphic_id: int,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Graphic).where(Graphic.id == graphic_id))
    graphic = result.scalar_one_or_none()
    if not graphic:
        raise HTTPException(404, "Graphic not found")

    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(400, f"File type not allowed. Use: {', '.join(ALLOWED_TYPES)}")

    content = await file.read()
    if len(content) > MAX_SIZE_BYTES:
        raise HTTPException(400, "File exceeds 10 MB limit")

    ext = Path(file.filename or "image.jpg").suffix or ".jpg"
    filename = f"hakiba_{graphic_id}_{int(time.time())}{ext}"
    upload_dir = Path(settings.UPLOAD_PATH)
    upload_dir.mkdir(parents=True, exist_ok=True)
    dest = upload_dir / filename
    dest.write_bytes(content)

    graphic.upload_url = str(dest)
    graphic.upload_filename = filename
    graphic.engine = "uploaded"
    graphic.status = "image_uploaded"
    await db.commit()
    await db.refresh(graphic)
    return _graphic_dict(graphic)


@router.get("/{graphic_id}/image")
async def get_graphic_image(graphic_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Graphic).where(Graphic.id == graphic_id))
    graphic = result.scalar_one_or_none()
    if not graphic:
        raise HTTPException(404, "Graphic not found")
    if not graphic.upload_url:
        raise HTTPException(404, "No image uploaded yet")
    path = Path(graphic.upload_url)
    if not path.exists():
        raise HTTPException(404, "Image file not found on disk")
    return FileResponse(path=str(path), filename=graphic.upload_filename or path.name)


@router.delete("/{graphic_id}/image")
async def delete_graphic_image(graphic_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Graphic).where(Graphic.id == graphic_id))
    graphic = result.scalar_one_or_none()
    if not graphic:
        raise HTTPException(404, "Graphic not found")

    # Delete file from disk if present
    if graphic.upload_url:
        try:
            Path(graphic.upload_url).unlink(missing_ok=True)
        except Exception:
            pass

    graphic.upload_url = None
    graphic.upload_filename = None
    graphic.engine = "prompt_only"
    graphic.status = "prompt_ready"
    await db.commit()
    await db.refresh(graphic)
    return _graphic_dict(graphic)
