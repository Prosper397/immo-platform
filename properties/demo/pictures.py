"""
Photos de démonstration dessinées avec Pillow.

Aucun fichier binaire dans le dépôt et aucun droit d'auteur à gérer. Le dessin
est fait en double taille puis réduit, ce qui lisse les contours.
"""

import io
import random
from collections.abc import Callable

from django.core.files.base import ContentFile
from PIL import Image, ImageDraw, ImageOps

WIDTH, HEIGHT = 1200, 800
SCALE = 2

# (format Pillow, extension) : les trois formats acceptés par le site.
FORMATS = (("JPEG", "jpg"), ("PNG", "png"), ("WEBP", "webp"))

WALLS = ("#f0e6d2", "#e6d3b8", "#dfe3d6", "#ead9cc", "#e3e6e4")
ACCENTS = ("#a8452a", "#21563f", "#b98a3e", "#2f4a63", "#7d3b4a")
FLOORS = ("#b98a5e", "#8f6746", "#c9b79c", "#9c7b5a")
SKIES = (("#8fc1d4", "#eef3ea"), ("#6fa9c9", "#f6e7cf"), ("#e2a76f", "#f8ead0"))

WHITE, INK, LEAF, DARK_LEAF = "#fbf8f1", "#2b2f2c", "#3f7a52", "#245238"


class Canvas:
    """Surface de dessin en coordonnées 1200 × 800, quelle que soit l'échelle."""

    def __init__(self, top: str, bottom: str) -> None:
        gradient = Image.linear_gradient("L").resize((WIDTH * SCALE, HEIGHT * SCALE))
        self.image = ImageOps.colorize(gradient, top, bottom)
        self.draw = ImageDraw.Draw(self.image)

    @staticmethod
    def _scaled(values: tuple[float, ...]) -> list[float]:
        return [value * SCALE for value in values]

    def box(self, x: float, y: float, w: float, h: float, color: str, radius: float = 0) -> None:
        """Rectangle, défini par son coin supérieur gauche et sa taille."""
        corners = self._scaled((x, y, x + w, y + h))
        self.draw.rounded_rectangle(corners, radius * SCALE, fill=color)

    def oval(self, x: float, y: float, w: float, h: float, color: str) -> None:
        """Ellipse inscrite dans un rectangle."""
        self.draw.ellipse(self._scaled((x, y, x + w, y + h)), fill=color)

    def shape(self, color: str, *points: float) -> None:
        """Polygone, défini par une suite x, y, x, y…"""
        self.draw.polygon(self._scaled(points), fill=color)

    def line(self, color: str, width: float, *points: float) -> None:
        """Ligne brisée aux angles adoucis."""
        self.draw.line(self._scaled(points), fill=color, width=round(width * SCALE), joint="curve")


# ----------------------------------------------------------
# Éléments réutilisés
# ----------------------------------------------------------
def _window(canvas: Canvas, x: float, y: float, w: float, h: float, frame: str) -> None:
    """Fenêtre à deux vantaux avec un reflet."""
    canvas.box(x - 8, y - 8, w + 16, h + 16, frame)
    canvas.box(x, y, w, h, "#9fc6cf")
    canvas.shape("#bcdadf", x, y + h * 0.7, x + w * 0.7, y, x + w, y, x + w, y + h * 0.1, x, y + h)
    canvas.box(x + w / 2 - 4, y, 8, h, frame)


def _palm(canvas: Canvas, x: float, base: float, height: float) -> None:
    """Palmier : tronc légèrement courbe et sept palmes."""
    top = base - height
    canvas.line("#7a5a3a", 16, x, base, x + 8, base - height / 2, x + 24, top)
    for dx, dy in (
        (-120, 20),
        (-105, -40),
        (-50, -80),
        (20, -90),
        (90, -65),
        (130, -10),
        (115, 45),
    ):
        middle = (x + 24 + dx * 0.55, top + dy * 0.9 - 18)
        canvas.line(LEAF, 13, x + 24, top, *middle, x + 24 + dx, top + dy + 14)


def _claustra(canvas: Canvas, x: float, y: float, columns: int, rows: int, color: str) -> None:
    """Panneau ajouré, rappel du motif du site."""
    size = 36
    canvas.box(x - 6, y - 6, columns * size + 12, rows * size + 12, color)
    for column in range(columns):
        for row in range(rows):
            canvas.oval(x + column * size + 4, y + row * size + 4, size - 8, size - 8, INK)


def _garden(canvas: Canvas, rng: random.Random, horizon: float) -> None:
    """Sol extérieur, allée et haie."""
    for x in range(-40, WIDTH, 90):
        canvas.oval(x, horizon - rng.randint(22, 46), 120, 80, rng.choice((LEAF, DARK_LEAF)))
    canvas.box(0, horizon, WIDTH, HEIGHT - horizon, "#c79a6b")
    canvas.box(0, horizon, WIDTH, 14, "#8aa56f")


def _room(rng: random.Random) -> Canvas:
    """Pièce vide : mur, plinthe et sol en perspective."""
    wall, floor = rng.choice(WALLS), rng.choice(FLOORS)
    canvas = Canvas(wall, wall)
    canvas.box(0, 560, WIDTH, 240, floor)
    for x in range(-600, 1801, 150):
        canvas.line("#7d5f42", 1, 600 + (x - 600) * 0.6, 560, x, HEIGHT)
    canvas.box(0, 548, WIDTH, 14, WHITE)
    return canvas


# ----------------------------------------------------------
# Scènes
# ----------------------------------------------------------
def _draw_villa(rng: random.Random) -> Canvas:
    canvas = Canvas(*rng.choice(SKIES))
    wall, accent = rng.choice(WALLS), rng.choice(ACCENTS)
    _garden(canvas, rng, 620)
    _palm(canvas, 150, 650, 400)
    canvas.box(300, 210, 330, 440, wall)
    canvas.box(280, 186, 370, 28, WHITE)
    canvas.box(630, 330, 420, 320, accent)
    canvas.box(610, 306, 470, 28, WHITE)
    _claustra(canvas, 348, 260, 3, 7, WHITE)
    _window(canvas, 500, 270, 90, 130, INK)
    _window(canvas, 690, 380, 300, 90, WHITE)
    canvas.box(690, 520, 150, 130, "#f3e3bf")
    canvas.box(860, 520, 130, 130, INK)
    canvas.box(500, 480, 90, 170, "#6b4226")
    canvas.shape("#e4d8c3", 480, 650, 610, 650, 720, 800, 420, 800)
    return canvas


def _draw_house(rng: random.Random) -> Canvas:
    canvas = Canvas(*rng.choice(SKIES))
    wall, accent = rng.choice(WALLS), rng.choice(ACCENTS)
    _garden(canvas, rng, 600)
    _palm(canvas, 1030, 640, 360)
    canvas.box(220, 370, 700, 270, wall)
    canvas.shape("#9a4a30", 170, 380, 300, 240, 840, 240, 970, 380)
    canvas.shape("#7f3a25", 170, 380, 970, 380, 970, 396, 170, 396)
    _window(canvas, 290, 440, 140, 110, accent)
    _window(canvas, 710, 440, 140, 110, accent)
    canvas.box(510, 440, 110, 200, accent)
    canvas.oval(592, 535, 12, 12, "#e0bd7a")
    canvas.box(470, 640, 190, 16, WHITE)
    canvas.shape("#e4d8c3", 490, 656, 640, 656, 760, 800, 380, 800)
    return canvas


def _draw_building(rng: random.Random) -> Canvas:
    canvas = Canvas(*rng.choice(SKIES))
    wall, accent = rng.choice(WALLS), rng.choice(ACCENTS)
    _garden(canvas, rng, 650)
    canvas.box(280, 90, 640, 600, wall)
    canvas.box(260, 70, 680, 26, WHITE)
    for floor in range(3):
        top = 130 + floor * 165
        for x in (330, 740):
            _window(canvas, x, top, 130, 90, INK)
            canvas.box(x - 24, top + 90, 178, 38, accent)
            canvas.box(x - 32, top + 84, 194, 8, WHITE)
    _claustra(canvas, 546, 126, 3, 12, WHITE)
    canvas.box(540, 590, 120, 100, "#6b4226")
    _palm(canvas, 120, 690, 330)
    return canvas


def _draw_living(rng: random.Random) -> Canvas:
    canvas = _room(rng)
    accent, cushion = rng.sample(ACCENTS, 2)
    _window(canvas, 130, 130, 300, 290, WHITE)
    canvas.box(96, 96, 46, 400, accent)
    canvas.box(418, 96, 46, 400, accent)
    canvas.box(84, 86, 392, 12, "#7a5a3a")
    canvas.box(680, 140, 250, 170, "#7a5a3a")
    canvas.box(692, 152, 226, 146, WHITE)
    canvas.oval(770, 180, 80, 80, cushion)
    canvas.oval(240, 660, 760, 110, "#eadfc8")
    canvas.box(540, 410, 520, 150, accent, 26)
    canvas.box(510, 480, 90, 140, accent, 24)
    canvas.box(1000, 480, 90, 140, accent, 24)
    canvas.box(580, 510, 440, 100, accent, 18)
    canvas.box(585, 512, 210, 50, WHITE, 14)
    canvas.box(805, 512, 210, 50, WHITE, 14)
    canvas.box(620, 430, 90, 90, cushion, 16)
    canvas.box(900, 430, 90, 90, "#e0bd7a", 16)
    canvas.oval(330, 610, 260, 60, "#7a5a3a")
    canvas.box(380, 640, 12, 90, "#5f452c")
    canvas.box(528, 640, 12, 90, "#5f452c")
    return canvas


def _draw_bedroom(rng: random.Random) -> Canvas:
    canvas = _room(rng)
    accent, second = rng.sample(ACCENTS, 2)
    _window(canvas, 860, 130, 220, 260, WHITE)
    canvas.box(826, 100, 44, 390, second)
    canvas.box(1070, 100, 44, 390, second)
    canvas.box(200, 280, 520, 290, "#7a5a3a", 18)
    canvas.box(180, 460, 560, 200, WHITE, 20)
    canvas.box(230, 400, 200, 90, "#f3ead8", 24)
    canvas.box(490, 400, 200, 90, "#f3ead8", 24)
    canvas.box(180, 520, 560, 170, accent, 18)
    canvas.box(180, 520, 560, 34, "#e0bd7a")
    canvas.box(760, 500, 110, 160, "#8f6746", 6)
    canvas.box(808, 430, 12, 70, INK)
    canvas.shape("#f6e3b0", 780, 440, 798, 370, 832, 370, 850, 440)
    canvas.box(350, 120, 220, 110, "#7a5a3a")
    canvas.box(360, 130, 200, 90, second)
    return canvas


def _draw_kitchen(rng: random.Random) -> Canvas:
    canvas = _room(rng)
    accent = rng.choice(ACCENTS)
    for x in range(100, 1100, 50):
        for y in range(290, 430, 35):
            canvas.box(x + 1, y + 1, 48, 33, WHITE)
    for x in (100, 270, 760, 930):
        canvas.box(x, 100, 164, 160, accent, 4)
        canvas.box(x + 136, 220, 8, 28, "#e0bd7a")
    _window(canvas, 480, 110, 240, 150, WHITE)
    canvas.box(80, 420, 1040, 24, "#e4d8c3")
    for x in range(100, 1000, 166):
        canvas.box(x, 444, 160, 180, accent, 4)
        canvas.box(x + 56, 462, 48, 8, "#e0bd7a")
    canvas.box(764, 444, 160, 180, INK, 4)
    canvas.box(782, 500, 124, 90, "#5b6560", 6)
    canvas.box(80, 624, 1040, 14, INK)
    canvas.line("#8b9490", 10, 600, 420, 600, 350, 650, 350, 650, 380)
    canvas.box(180, 370, 70, 50, "#b98a3e", 10)
    canvas.oval(300, 392, 90, 28, "#a8452a")
    return canvas


def _draw_plot(rng: random.Random) -> Canvas:
    canvas = Canvas(*rng.choice(SKIES))
    for x in range(-100, WIDTH, 260):
        canvas.oval(x, 330 + rng.randint(-30, 30), 420, 260, "#7fa088")
    canvas.box(0, 440, WIDTH, 360, "#b9794a")
    canvas.shape("#cf9562", 160, 500, 1040, 500, 1240, 800, -40, 800)
    for _ in range(26):
        x, y = rng.randint(40, 1140), rng.randint(520, 770)
        canvas.oval(x, y, rng.randint(24, 60), rng.randint(8, 16), rng.choice(("#8aa56f", LEAF)))
    _palm(canvas, rng.randint(150, 950), 440, rng.randint(230, 320))  # Derrière le mur.
    canvas.box(0, 400, WIDTH, 70, rng.choice(WALLS))
    canvas.box(0, 392, WIDTH, 12, "#a98f72")
    for x in (170, 1010):
        canvas.box(x, 470, 22, 70, WHITE)
        canvas.box(x, 470, 22, 18, "#a8452a")
    return canvas


SCENES: dict[str, Callable[[random.Random], Canvas]] = {
    "villa": _draw_villa,
    "house": _draw_house,
    "building": _draw_building,
    "living": _draw_living,
    "bedroom": _draw_bedroom,
    "kitchen": _draw_kitchen,
    "plot": _draw_plot,
}


def draw_picture(scene: str, listing: int, position: int) -> ContentFile:
    """
    Dessine une photo reproductible.

    Args:
        scene: nom d'une scène de ``SCENES``.
        listing: rang de l'annonce, qui fait varier les couleurs.
        position: rang de la photo dans l'annonce.
    """
    rng = random.Random(f"immo-photo:{listing}:{position}")
    picture = SCENES[scene](rng).image.reduce(SCALE)
    if rng.random() < 0.5:
        picture = ImageOps.mirror(picture)
    image_format, extension = FORMATS[(listing + position) % len(FORMATS)]
    buffer = io.BytesIO()
    picture.save(buffer, image_format)
    return ContentFile(buffer.getvalue(), name=f"demo.{extension}")
