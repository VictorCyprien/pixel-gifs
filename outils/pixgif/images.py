"""Images RVBA en mémoire et leurs opérations."""

import subprocess
from dataclasses import dataclass
from pathlib import Path

from pixgif.format import COTE_MAX

DELAI = 60  # secondes, pour chaque appel à ffmpeg


@dataclass(frozen=True)
class Image:
    largeur: int
    hauteur: int
    rgba: bytes  # 4 octets par pixel, lignes de haut en bas


def unie(largeur: int, hauteur: int, couleur: tuple[int, int, int, int]) -> Image:
    return Image(largeur, hauteur, bytes(couleur) * (largeur * hauteur))


def pixel(image: Image, x: int, y: int) -> tuple[int, int, int, int]:
    debut = (y * image.largeur + x) * 4
    return tuple(image.rgba[debut : debut + 4])


def verifier_taille(largeur: int, hauteur: int, chemin: Path) -> None:
    """Refuse, avant tout décodage, la taille annoncée par l'en-tête."""
    if not (0 < largeur <= COTE_MAX and 0 < hauteur <= COTE_MAX):
        raise ValueError(
            f"taille refusée ({largeur} × {hauteur}, côtés de 1 à {COTE_MAX}) : {chemin}"
        )


def lire_png(chemin: Path) -> Image:
    # La taille vient d'IHDR, exigé en premier bloc : c'est celle que ffmpeg lira.
    # Un fichier absent lève ici, avant ffmpeg.
    with open(chemin, "rb") as fichier:
        entete = fichier.read(24)
    if len(entete) < 24 or not entete.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"):
        raise ValueError(f"pas un PNG : {chemin}")
    largeur = int.from_bytes(entete[16:20])
    hauteur = int.from_bytes(entete[20:24])
    verifier_taille(largeur, hauteur, chemin)
    rgba = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-f", "png_pipe", "-i", f"file:{chemin}",
         "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgba", "-"],
        check=True,
        capture_output=True,
        timeout=DELAI,
    ).stdout
    if len(rgba) != largeur * hauteur * 4:
        raise ValueError(f"image illisible en entier : {chemin}")
    return Image(largeur, hauteur, rgba)


def ecrire_png(image: Image, chemin: Path) -> None:
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba",
         "-s", f"{image.largeur}x{image.hauteur}", "-i", "-",
         "-frames:v", "1", "-f", "image2", "-c:v", "png", "-update", "1", f"file:{chemin}"],
        input=image.rgba,
        check=True,
        capture_output=True,
        timeout=DELAI,
    )


def poser(fond: Image, calque: Image, x: int, y: int) -> Image:
    """Pose le calque sur le fond en (x, y) ; l'alpha du résultat est celui du fond."""
    rgba = bytearray(fond.rgba)
    for cy in range(max(0, -y), min(calque.hauteur, fond.hauteur - y)):
        for cx in range(max(0, -x), min(calque.largeur, fond.largeur - x)):
            *couleur, alpha = pixel(calque, cx, cy)
            debut = ((y + cy) * fond.largeur + x + cx) * 4
            for i, valeur in enumerate(couleur):
                # Mélange non prémultiplié, arrondi au plus proche.
                rgba[debut + i] = (valeur * alpha + rgba[debut + i] * (255 - alpha) + 127) // 255
    return Image(fond.largeur, fond.hauteur, bytes(rgba))


def opaque_hors(calque: Image, x: int, y: int, largeur: int, hauteur: int) -> bool:
    """Vrai si le calque posé en (x, y) a un pixel visible hors du cadre."""
    return any(
        pixel(calque, cx, cy)[3] and not (0 <= x + cx < largeur and 0 <= y + cy < hauteur)
        for cy in range(calque.hauteur)
        for cx in range(calque.largeur)
    )
