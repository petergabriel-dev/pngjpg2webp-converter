import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from src.converter import WEBP_QUALITY, convert_image, convert_images, is_supported_image


class ConverterTests(unittest.TestCase):
    def test_converts_jpg_to_webp(self) -> None:
        with TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            source = tmp_path / "photo.jpg"
            output_dir = tmp_path / "output"
            output_dir.mkdir()
            Image.new("RGB", (8, 8), (20, 40, 60)).save(source, "JPEG")

            result = convert_image(source, output_dir)

            self.assertTrue(result.success, result.error)
            self.assertEqual(output_dir / "photo.webp", result.output_path)
            self.assertTrue(result.output_path.exists())
            with Image.open(result.output_path) as converted:
                self.assertEqual("WEBP", converted.format)

    def test_preserves_png_alpha(self) -> None:
        with TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            source = tmp_path / "transparent.png"
            output_dir = tmp_path / "output"
            output_dir.mkdir()
            image = Image.new("RGBA", (8, 8), (255, 0, 0, 0))
            image.putpixel((0, 0), (255, 0, 0, 128))
            image.save(source, "PNG")

            result = convert_image(source, output_dir)

            self.assertTrue(result.success, result.error)
            with Image.open(result.output_path) as converted:
                self.assertEqual("WEBP", converted.format)
                self.assertEqual("RGBA", converted.mode)
                self.assertLess(converted.getpixel((1, 1))[3], 255)

    def test_duplicate_output_gets_suffix_without_overwrite(self) -> None:
        with TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            source = tmp_path / "photo.jpeg"
            output_dir = tmp_path / "output"
            output_dir.mkdir()
            Image.new("RGB", (8, 8), (20, 40, 60)).save(source, "JPEG")
            existing = output_dir / "photo.webp"
            existing.write_bytes(b"existing")

            result = convert_image(source, output_dir)

            self.assertTrue(result.success, result.error)
            self.assertEqual(output_dir / "photo_1.webp", result.output_path)
            self.assertEqual(b"existing", existing.read_bytes())
            self.assertTrue(result.output_path.exists())
            with Image.open(result.output_path) as converted:
                self.assertEqual("WEBP", converted.format)

    def test_batch_continues_after_unsupported_file(self) -> None:
        with TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            first = tmp_path / "first.jpg"
            bad = tmp_path / "bad.gif"
            last = tmp_path / "last.png"
            output_dir = tmp_path / "output"
            output_dir.mkdir()
            Image.new("RGB", (8, 8), (1, 2, 3)).save(first, "JPEG")
            bad.write_text("not supported")
            Image.new("RGBA", (8, 8), (0, 0, 0, 0)).save(last, "PNG")

            results = list(convert_images([first, bad, last], output_dir))

            self.assertEqual([True, False, True], [result.success for result in results])
            self.assertIsNotNone(results[1].error)
            self.assertTrue((output_dir / "first.webp").exists())
            self.assertTrue((output_dir / "last.webp").exists())

    def test_extension_filter_is_case_insensitive(self) -> None:
        self.assertTrue(is_supported_image(Path("PHOTO.JPG")))
        self.assertTrue(is_supported_image(Path("photo.JPEG")))
        self.assertTrue(is_supported_image(Path("photo.PNG")))
        self.assertFalse(is_supported_image(Path("photo.gif")))

    def test_fixed_webp_quality_is_90(self) -> None:
        self.assertEqual(90, WEBP_QUALITY)


if __name__ == "__main__":
    unittest.main()
