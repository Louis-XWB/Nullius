"""Screen capture using macOS Quartz API."""

import base64
import io

import Quartz
from PIL import Image


def capture_screen(region: tuple[int, int, int, int] | None = None) -> Image.Image:
    """Capture the screen and return a PIL Image.

    Args:
        region: Optional (x, y, width, height) to capture a specific area.
                If None, captures the entire main display.
    """
    if region:
        x, y, w, h = region
        rect = Quartz.CGRectMake(x, y, w, h)
    else:
        rect = Quartz.CGRectInfinite

    image_ref = Quartz.CGWindowListCreateImage(
        rect,
        Quartz.kCGWindowListOptionOnScreenOnly,
        Quartz.kCGNullWindowID,
        Quartz.kCGWindowImageDefault,
    )

    if image_ref is None:
        raise RuntimeError(
            "Failed to capture screen. Check Screen Recording permission."
        )

    width = Quartz.CGImageGetWidth(image_ref)
    height = Quartz.CGImageGetHeight(image_ref)
    bytes_per_row = Quartz.CGImageGetBytesPerRow(image_ref)
    data_provider = Quartz.CGImageGetDataProvider(image_ref)
    data = Quartz.CGDataProviderCopyData(data_provider)

    img = Image.frombytes("RGBA", (width, height), data, "raw", "BGRA", bytes_per_row)
    return img


def capture_to_base64(
    region: tuple[int, int, int, int] | None = None,
    max_width: int = 1280,
    quality: int = 70,
) -> str:
    """Capture screen and return as base64-encoded JPEG.

    Downscales to max_width to reduce token cost when sending to AI.
    """
    img = capture_screen(region)

    # Downscale if needed
    if img.width > max_width:
        ratio = max_width / img.width
        new_size = (max_width, int(img.height * ratio))
        img = img.resize(new_size, Image.LANCZOS)

    # Convert to RGB (JPEG doesn't support alpha)
    img = img.convert("RGB")

    buffer = io.BytesIO()
    img.save(buffer, format="JPEG", quality=quality)
    return base64.b64encode(buffer.getvalue()).decode("utf-8")


def capture_to_file(
    path: str, region: tuple[int, int, int, int] | None = None
) -> None:
    """Capture screen and save to a file."""
    img = capture_screen(region)
    img.save(path)
