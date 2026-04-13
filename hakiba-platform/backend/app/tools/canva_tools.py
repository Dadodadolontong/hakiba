"""
Canva Connect API integration helpers.
All functions are async and raise CanvaAPIError on failure.
"""
import asyncio
import logging
from pathlib import Path

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

CANVA_BASE = "https://api.canva.com/rest/v1"


class CanvaAPIError(Exception):
    pass


def _auth_headers(access_token: str) -> dict:
    return {"Authorization": f"Bearer {access_token}"}


async def list_brand_templates(
    access_token: str, prefix: str = "hakiba_"
) -> list[dict]:
    """Return Canva designs whose title starts with *prefix*."""
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(
            f"{CANVA_BASE}/designs",
            headers=_auth_headers(access_token),
        )
        if resp.status_code != 200:
            raise CanvaAPIError(f"list_designs failed: {resp.status_code} {resp.text}")
        designs = resp.json().get("items", [])
        return [
            {"id": d["id"], "title": d.get("title", ""), "url": d.get("urls", {}).get("view_url", "")}
            for d in designs
            if d.get("title", "").startswith(prefix)
        ]


async def upload_asset(
    access_token: str, image_url: str, name: str
) -> str:
    """Upload an image to Canva asset library. Returns asset_id."""
    # Fetch or read bytes
    if image_url.startswith("http"):
        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.get(image_url)
            r.raise_for_status()
            data = r.content
            content_type = r.headers.get("content-type", "image/jpeg")
    else:
        path = Path(image_url)
        data = path.read_bytes()
        content_type = "image/jpeg"

    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(
            f"{CANVA_BASE}/assets",
            headers=_auth_headers(access_token),
            files={"file": (name, data, content_type)},
            data={"name": name},
        )
        if resp.status_code not in (200, 201):
            raise CanvaAPIError(f"upload_asset failed: {resp.status_code} {resp.text}")
        return resp.json()["asset"]["id"]


async def create_design(
    access_token: str, template_id: str, data_fields: dict
) -> str:
    """Create a design from a template with autofill data. Returns design_id."""
    payload = {
        "design_type": "from_template",
        "template_id": template_id,
        "autofill_data": data_fields,
    }
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            f"{CANVA_BASE}/designs",
            headers=_auth_headers(access_token),
            json=payload,
        )
        if resp.status_code not in (200, 201):
            raise CanvaAPIError(f"create_design failed: {resp.status_code} {resp.text}")
        return resp.json()["design"]["id"]


async def export_design(
    access_token: str,
    design_id: str,
    format: str = "png",
    storage_path: str | None = None,
) -> str:
    """Export a design, poll until ready, download, and return local file path."""
    storage_path = storage_path or settings.GRAPHIC_STORAGE_PATH
    Path(storage_path).mkdir(parents=True, exist_ok=True)

    async with httpx.AsyncClient(timeout=30) as client:
        # Start export
        resp = await client.post(
            f"{CANVA_BASE}/exports",
            headers=_auth_headers(access_token),
            json={"design_id": design_id, "format": {"type": format}},
        )
        if resp.status_code not in (200, 201, 202):
            raise CanvaAPIError(f"export_design start failed: {resp.status_code} {resp.text}")

        export_id = resp.json().get("export", {}).get("id") or resp.json().get("id")
        if not export_id:
            raise CanvaAPIError(f"No export_id in response: {resp.text}")

        # Poll until done
        for _ in range(30):
            await asyncio.sleep(2)
            poll = await client.get(
                f"{CANVA_BASE}/exports/{export_id}",
                headers=_auth_headers(access_token),
            )
            if poll.status_code != 200:
                raise CanvaAPIError(f"export poll failed: {poll.status_code}")
            status = poll.json().get("export", {}).get("status") or poll.json().get("status")
            if status == "success":
                urls = poll.json().get("export", {}).get("urls") or poll.json().get("urls", [])
                dl_url = urls[0] if urls else None
                if not dl_url:
                    raise CanvaAPIError("Export succeeded but no download URL")
                # Download file
                dl = await client.get(dl_url)
                dl.raise_for_status()
                out_path = str(Path(storage_path) / f"{design_id}.{format}")
                Path(out_path).write_bytes(dl.content)
                return out_path
            elif status == "failed":
                raise CanvaAPIError("Canva export failed")

    raise CanvaAPIError("Export timed out after 60 seconds")
