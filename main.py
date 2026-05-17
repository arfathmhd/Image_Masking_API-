"""
Image Masking API — FastAPI
============================
Provides REST endpoints to apply image masks using Pillow (PIL):
  - POST /image/mask/background : Replace pixels near a target color with transparency
  - POST /image/mask/circle     : Keep only a circular region; everything else becomes transparent
  - POST /image/mask/polygon    : Keep only a polygon region; everything else becomes transparent
  - POST /image/mask/custom     : Apply a binary mask image (white=keep, black=transparent)
"""

from fastapi import FastAPI, UploadFile, File, Form, Response, HTTPException
from PIL import Image, ImageDraw
import io
import json

# ---------------------------------------------------------------------------
# App initialisation
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Image Masking API",
    description="FastAPI service for applying various image masks using Pillow.",
    version="1.0.0",
)


# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def _read_image(file_bytes: bytes) -> Image.Image:
    """Open image bytes and convert to RGBA."""
    try:
        return Image.open(io.BytesIO(file_bytes)).convert("RGBA")
    except Exception:
        raise HTTPException(status_code=400, detail="Could not open the uploaded file as an image.")


def _to_png_response(image: Image.Image) -> Response:
    """Serialize a PIL image to a PNG Response."""
    out = io.BytesIO()
    image.save(out, format="PNG")
    out.seek(0)
    return Response(content=out.getvalue(), media_type="image/png")


# ---------------------------------------------------------------------------
# Endpoint 1 — Replace pixels near a target color with transparency
# ---------------------------------------------------------------------------

@app.post("/image/mask/background", summary="Replace pixels near a target color with transparency")
async def mask_background(
    file: UploadFile = File(..., description="Input image file"),
    threshold: int = Form(..., ge=0, le=255, description="Color distance tolerance (0-255)"),
    color: str = Form(..., description='Target color as JSON array, e.g. "[255,255,255]"'),
):
    """
    Replace every pixel whose R, G, B channels are each within *threshold*
    of the given *color* with full transparency (alpha = 0).
    Returns a PNG image (RGBA).
    """
    # Parse color
    try:
        color_str = color.strip()
        if not color_str.startswith("["):
            color_str = f"[{color_str}]"
        target_color = json.loads(color_str)
        if not isinstance(target_color, list) or len(target_color) != 3:
            raise ValueError
        r_t, g_t, b_t = (int(c) for c in target_color)
        if not all(0 <= v <= 255 for v in (r_t, g_t, b_t)):
            raise ValueError
    except (ValueError, TypeError):
        raise HTTPException(status_code=422, detail="color must be a JSON array of three integers [R, G, B] in range 0-255.")

    image = _read_image(await file.read())
    pixels = list(image.getdata())

    new_pixels = []
    for r, g, b, a in pixels:
        if abs(r - r_t) <= threshold and abs(g - g_t) <= threshold and abs(b - b_t) <= threshold:
            new_pixels.append((r, g, b, 0))   # make transparent, keep original RGB
        else:
            new_pixels.append((r, g, b, a))

    image.putdata(new_pixels)
    return _to_png_response(image)


# ---------------------------------------------------------------------------
# Endpoint 2 — Keep only a circular region; everything else becomes transparent
# ---------------------------------------------------------------------------

@app.post("/image/mask/circle", summary="Keep only the circular region; everything else becomes transparent")
async def mask_circle(
    file: UploadFile = File(..., description="Input image file"),
    cx: int = Form(..., description="X coordinate of circle center (pixels)"),
    cy: int = Form(..., description="Y coordinate of circle center (pixels)"),
    radius: int = Form(..., gt=0, description="Radius of the circle (pixels)"),
):
    """
    Pixels **outside** the circle defined by *(cx, cy, radius)* become
    fully transparent.  Pixels inside are left unchanged.
    Returns a PNG image (RGBA).
    """
    image = _read_image(await file.read())
    width, height = image.size

    # Build a greyscale mask: white inside circle, black outside
    mask = Image.new("L", (width, height), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse(
        [cx - radius, cy - radius, cx + radius, cy + radius],
        fill=255,
    )

    # Apply mask to alpha channel
    image.putalpha(mask)
    return _to_png_response(image)


# ---------------------------------------------------------------------------
# Endpoint 3 — Keep only a polygon region; everything else becomes transparent
# ---------------------------------------------------------------------------

@app.post("/image/mask/polygon", summary="Keep only the polygon region; everything else becomes transparent")
async def mask_polygon(
    file: UploadFile = File(..., description="Input image file"),
    points: str = Form(
        ...,
        description='Polygon vertices as a JSON array of [x,y] pairs, e.g. "[[10,10],[200,10],[200,200],[10,200]]"',
    ),
):
    """
    Pixels **outside** the polygon defined by *points* become fully
    transparent.  Pixels inside are left unchanged.
    Returns a PNG image (RGBA).
    """
    # Parse polygon points
    try:
        points_str = points.strip()
        if not points_str.startswith("["):
            points_str = f"[{points_str}]"
        raw = json.loads(points_str)
        if not isinstance(raw, list) or len(raw) < 3:
            raise ValueError("At least 3 points are required to form a polygon.")
        polygon = [tuple(int(v) for v in pt) for pt in raw]
        if any(len(pt) != 2 for pt in polygon):
            raise ValueError("Each point must have exactly 2 coordinates [x, y].")
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=f"Invalid points format: {exc}")

    image = _read_image(await file.read())
    width, height = image.size

    # Build a greyscale mask: white inside polygon, black outside
    mask = Image.new("L", (width, height), 0)
    draw = ImageDraw.Draw(mask)
    draw.polygon(polygon, fill=255)

    image.putalpha(mask)
    return _to_png_response(image)


# ---------------------------------------------------------------------------
# Endpoint 4 — Apply a binary mask image (white=keep, black=transparent)
# ---------------------------------------------------------------------------

@app.post("/image/mask/custom", summary="Apply a binary mask image (white=keep, black=transparent)")
async def mask_custom(
    file: UploadFile = File(..., description="Input image file"),
    mask_file: UploadFile = File(..., description="Binary mask image (same dimensions as input; white=keep, black=transparent)"),
):
    """
    Apply a user-supplied binary mask to the image.

    * **White** pixels in the mask → corresponding image pixel is **kept**.
    * **Black** pixels in the mask → corresponding image pixel becomes **transparent**.

    The mask and the image must have the **same dimensions**.
    Returns a PNG image (RGBA).
    """
    image = _read_image(await file.read())

    try:
        mask_bytes = await mask_file.read()
        mask_image = Image.open(io.BytesIO(mask_bytes)).convert("L")
    except Exception:
        raise HTTPException(status_code=400, detail="Could not open the mask file as an image.")

    # Validate dimensions
    if image.size != mask_image.size:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Dimension mismatch: input image is {image.size[0]}x{image.size[1]}, "
                f"but mask is {mask_image.size[0]}x{mask_image.size[1]}. "
                "Both must have identical width and height."
            ),
        )

    # Use the greyscale mask directly as the alpha channel
    image.putalpha(mask_image)
    return _to_png_response(image)