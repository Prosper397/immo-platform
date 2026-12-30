"""
Sécurité des photos : validation stricte et normalisation.
"""

import io

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase
from PIL import Image

from properties import images
from properties.images import (
    normalize_property_image,
    property_image_path,
    validate_property_image,
)
from tests.factories import image_upload


class ValidateImageTests(SimpleTestCase):
    """Chaque limite est vérifiée par son code d'erreur."""

    def assert_refused(self, upload: SimpleUploadedFile, code: str) -> None:
        with self.assertRaises(ValidationError) as caught:
            validate_property_image(upload)
        self.assertEqual(caught.exception.code, code)

    def test_accepts_supported_formats(self) -> None:
        for image_format in images.ALLOWED_FORMATS:
            with self.subTest(image_format=image_format):
                validate_property_image(image_upload(image_format=image_format))

    def test_refuses_other_format_even_when_renamed(self) -> None:
        self.assert_refused(image_upload("photo.jpg", image_format="GIF"), "image_invalid")

    def test_refuses_script_disguised_as_image(self) -> None:
        upload = SimpleUploadedFile("photo.jpg", b"<script>alert(1)</script>", "image/jpeg")
        self.assert_refused(upload, "image_invalid")

    def test_refuses_truncated_image(self) -> None:
        content = image_upload().read()
        self.assert_refused(
            SimpleUploadedFile("photo.jpg", content[: len(content) // 2]), "image_invalid"
        )

    def test_refuses_dimensions_out_of_range(self) -> None:
        self.assert_refused(image_upload(size=(images.MAX_SIDE + 1, 300)), "image_too_large")
        self.assert_refused(image_upload(size=(100, 100)), "image_too_small")

    def test_refuses_heavy_file(self) -> None:
        content = image_upload().read() + b"\0" * images.MAX_UPLOAD_BYTES
        self.assert_refused(SimpleUploadedFile("photo.jpg", content), "image_too_heavy")


class NormalizeImageTests(SimpleTestCase):
    """Le fichier stocké n'est jamais celui qui a été envoyé."""

    def test_removes_exif_and_applies_orientation(self) -> None:
        exif = Image.Exif()
        exif[0x0112] = 6  # Orientation : pivoter de 90°.
        exif[0x8825] = {1: "N", 2: (6.0, 8.0, 0.0)}  # Position GPS.
        upload = image_upload(size=(800, 600), exif=exif.tobytes())
        self.assertTrue(Image.open(upload).getexif())

        with Image.open(normalize_property_image(upload)) as result:
            self.assertEqual(result.format, "WEBP")
            self.assertEqual(result.size, (600, 800))
            self.assertFalse(result.getexif())

    def test_reduces_large_image(self) -> None:
        with Image.open(normalize_property_image(image_upload(size=(4000, 3000)))) as result:
            self.assertEqual(result.size, (2048, 1536))

    def test_keeps_transparency(self) -> None:
        buffer = io.BytesIO()
        Image.new("RGBA", (400, 300), (0, 0, 0, 0)).save(buffer, "PNG")
        with Image.open(normalize_property_image(io.BytesIO(buffer.getvalue()))) as result:
            self.assertEqual(result.mode, "RGBA")

    def test_storage_path_hides_original_name(self) -> None:
        path = property_image_path(None, "../../maison de Kofi.PHP")
        self.assertRegex(path, r"^properties/\d{4}/\d{2}/[0-9a-f]{32}\.img$")
