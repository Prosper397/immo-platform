"""
Photos d'annonces : validation stricte et normalisation.

Deux étapes complémentaires :

1. ``validate_property_image`` refuse un fichier hors limites. Le format est
   déterminé par le contenu décodé, jamais par l'extension ou le type MIME
   annoncés par le navigateur, que l'expéditeur contrôle.
2. ``normalize_property_image`` réencode l'image. On ne conserve donc jamais les
   octets envoyés : les métadonnées EXIF (dont la position GPS du domicile) et
   les contenus cachés disparaissent, et le poids servi est réduit.
"""

import io
import uuid
from pathlib import PurePath
from typing import TYPE_CHECKING

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile, File
from django.utils import timezone
from PIL import Image, ImageOps

if TYPE_CHECKING:
    from properties.models import PropertyImage

ALLOWED_FORMATS = ("JPEG", "PNG", "WEBP")
ALLOWED_EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp")
MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MIN_WIDTH, MIN_HEIGHT = 320, 240
MAX_SIDE = 6000

OUTPUT_MAX_SIDE = 2048
OUTPUT_QUALITY = 82


def property_image_path(instance: "PropertyImage", filename: str) -> str:
    """
    Chemin de stockage aléatoire.

    Le nom d'origine est abandonné : il peut contenir des données personnelles
    et rendrait les URL devinables.
    """
    extension = PurePath(filename).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        extension = ".img"
    return f"properties/{timezone.now():%Y/%m}/{uuid.uuid4().hex}{extension}"


def validate_property_image(image: File) -> None:
    """
    Vérifie poids, format réel, dimensions et intégrité d'une photo envoyée.

    Raises:
        ValidationError: si la photo ne respecte pas une des limites.
    """
    # Photo déjà enregistrée : elle a été validée à son arrivée.
    if getattr(image, "_committed", False):
        return

    if image.size > MAX_UPLOAD_BYTES:
        raise ValidationError("La photo ne doit pas dépasser 5 Mo.", code="image_too_heavy")

    try:
        image.seek(0)
        # ``formats`` empêche Pillow de charger ses décodeurs plus exotiques.
        with Image.open(image, formats=ALLOWED_FORMATS) as picture:
            width, height = picture.size
            if max(width, height) > MAX_SIDE:
                raise ValidationError(
                    f"La photo ne doit pas dépasser {MAX_SIDE} pixels de côté.",
                    code="image_too_large",
                )
            if width < MIN_WIDTH or height < MIN_HEIGHT:
                raise ValidationError(
                    f"La photo doit mesurer au moins {MIN_WIDTH} × {MIN_HEIGHT} pixels.",
                    code="image_too_small",
                )
            # Décodage complet, après contrôle des dimensions : détecte un
            # fichier tronqué sans s'exposer à une bombe de décompression.
            picture.load()
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as error:
        raise ValidationError(
            "Fichier illisible ou format non accepté (JPEG, PNG ou WebP).",
            code="image_invalid",
        ) from error
    finally:
        image.seek(0)


def normalize_property_image(image: File) -> ContentFile:
    """
    Réencode une photo validée en WebP, orientée, redimensionnée, sans EXIF.

    Returns:
        ContentFile: nouvelle image, prête à être affectée au champ.
    """
    image.seek(0)
    with Image.open(image, formats=ALLOWED_FORMATS) as source:
        # L'orientation est stockée en EXIF : on l'applique avant de l'effacer.
        picture = ImageOps.exif_transpose(source)
        has_alpha = "A" in picture.getbands() or "transparency" in picture.info
        picture = picture.convert("RGBA" if has_alpha else "RGB")

    picture.thumbnail((OUTPUT_MAX_SIDE, OUTPUT_MAX_SIDE))
    buffer = io.BytesIO()
    # exif/icc vides : Pillow recopierait sinon les métadonnées de la source.
    picture.save(buffer, "WEBP", quality=OUTPUT_QUALITY, exif=b"", icc_profile=b"", xmp=b"")
    return ContentFile(buffer.getvalue(), name="photo.webp")
