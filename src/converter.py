"""Core image-to-WebP conversion utilities."""

from __future__ import annotations

from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Iterator, Optional, Union

from PIL import Image

SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png"}
WEBP_QUALITY = 90
PathInput = Union[str, Path]


@dataclass(frozen=True)
class ConversionResult:
    """Result for one attempted image conversion."""

    source_path: Path
    output_path: Optional[Path]
    success: bool
    error: Optional[str] = None


def is_supported_image(path: PathInput) -> bool:
    """Return True when path has supported JPG/JPEG/PNG extension."""

    return Path(path).suffix.lower() in SUPPORTED_EXTENSIONS


def convert_images(input_paths: Iterable[PathInput], output_folder: PathInput) -> Iterator[ConversionResult]:
    """Convert images to WebP one at a time, yielding one result per input."""

    output_dir = Path(output_folder).expanduser()
    for input_path in input_paths:
        yield convert_image(input_path, output_dir)


def convert_image(input_path: PathInput, output_folder: PathInput) -> ConversionResult:
    """Convert one JPG/JPEG/PNG image to WebP without overwriting existing files."""

    source_path = Path(input_path).expanduser()
    output_dir = Path(output_folder).expanduser()

    try:
        if not is_supported_image(source_path):
            raise ValueError("Unsupported file type. Use .jpg, .jpeg, or .png.")
        if not source_path.is_file():
            raise FileNotFoundError("Input file does not exist.")
        if not output_dir.is_dir():
            raise NotADirectoryError("Output folder does not exist.")

        with Image.open(source_path) as image:
            webp_image = _prepare_for_webp(image)
            try:
                output_path = _save_webp_without_overwrite(webp_image, source_path, output_dir)
            finally:
                if webp_image is not image:
                    webp_image.close()

        return ConversionResult(
            source_path=source_path,
            output_path=output_path,
            success=True,
        )
    except Exception as exc:  # Per-file failure; caller continues batch.
        return ConversionResult(
            source_path=source_path,
            output_path=None,
            success=False,
            error=str(exc),
        )


def _prepare_for_webp(image: Image.Image) -> Image.Image:
    """Return image in mode suitable for WebP, preserving alpha when present."""

    if image.mode in {"RGBA", "LA"}:
        return image.convert("RGBA")
    if image.mode == "P" and "transparency" in image.info:
        return image.convert("RGBA")
    if image.mode != "RGB":
        return image.convert("RGB")
    return image


def _save_webp_without_overwrite(image: Image.Image, source_path: Path, output_dir: Path) -> Path:
    """Save WebP using exclusive file creation so existing output is never overwritten."""

    stem = source_path.stem
    suffix_number = 0

    while True:
        suffix = "" if suffix_number == 0 else f"_{suffix_number}"
        output_path = output_dir / f"{stem}{suffix}.webp"

        try:
            output_file = output_path.open("xb")
        except FileExistsError:
            suffix_number += 1
            continue

        try:
            with output_file:
                image.save(output_file, format="WEBP", quality=WEBP_QUALITY)
        except Exception:
            with suppress(FileNotFoundError):
                output_path.unlink()
            raise

        return output_path
