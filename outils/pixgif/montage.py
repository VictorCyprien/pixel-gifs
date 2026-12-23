"""Composition des 16 images d'une humeur, écriture et relecture du GIF."""

import os
import subprocess
import tempfile
from functools import cache
from pathlib import Path

from pixgif.decor import grille
from pixgif.format import CADENCE, COULEURS_MAX, ECHELLE, LECTURE_IMAGES_MAX
from pixgif.images import DELAI, Image, lire_png, opaque_hors, poser, verifier_taille
from pixgif.reglages import Reglages, chemin_accessoire, chemin_source


class ErreurMontage(ValueError):
    pass


def composer(dossier: Path, reglages: Reglages, humeur: str, cadre: int | None = None) -> list[Image]:
    """Les images d'une humeur, de bas en haut : grille, accessoires derrière, sprite, devant.

    Les positions des réglages valent pour reglages.cadre : un autre cadre les décale pour que
    la scène reste centrée.
    """
    if humeur not in reglages.humeurs:
        raise ErreurMontage(f"humeur inconnue : {humeur}")
    h = reglages.humeurs[humeur]
    cadre = cadre or reglages.cadre
    charger_png = cache(lire_png)
    decalage = (cadre - reglages.cadre) // 2
    x, y = (c + decalage for c in h.sprite)

    images = []
    for i, n in enumerate(h.ordre):
        source = charger_png(chemin_source(dossier, h.animation, n))
        if opaque_hors(source, x, y, cadre, cadre):
            raise ErreurMontage(f"{humeur} : sprite coupé par le cadre, image {n}")

        calques = {False: [], True: []}  # derrière le sprite, devant lui
        for a in h.accessoires:
            nom = a.images[(i // a.tenue) % len(a.images)]
            ax, ay = (c + decalage for c in a.positions[i])
            calques[a.devant[i]].append((charger_png(chemin_accessoire(dossier, nom)), ax, ay))

        image = grille(cadre, i)
        for calque, cx, cy in [*calques[False], (source, x, y), *calques[True]]:
            image = poser(image, calque, cx, cy)
        images.append(image)
    return images


def ecrire_gif(images: list[Image], chemin: Path) -> None:
    """Écrit les images agrandies, en boucle infinie, avec une palette commune sans tramage."""
    filtre = (
        f"scale=iw*{ECHELLE}:ih*{ECHELLE}:flags=neighbor,split[a][b];"
        f"[a]palettegen=max_colors={COULEURS_MAX}:stats_mode=full:reserve_transparent=0[p];"
        "[b][p]paletteuse=dither=none"
    )
    # ffmpeg écrit à côté, puis le GIF prend la place de la destination : un lien est remplacé
    # sans être suivi, et un échec laisse l'ancien fichier.
    with tempfile.TemporaryDirectory(prefix=".ecriture-", dir=chemin.parent) as tampon:
        pret = Path(tampon) / "pret.gif"
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba",
             "-s", f"{images[0].largeur}x{images[0].hauteur}", "-r", str(CADENCE), "-i", "-",
             "-vf", filtre, "-loop", "0", "-f", "gif", f"file:{pret}"],
            input=b"".join(image.rgba for image in images),
            check=True,
            capture_output=True,
            timeout=DELAI,
        )
        os.replace(pret, chemin)


def lire_gif(chemin: Path) -> list[Image]:
    """Rend les images stockées dans le fichier, ni dupliquées ni jetées."""
    # La taille vient de l'en-tête ; un fichier absent lève ici, avant ffmpeg.
    with open(chemin, "rb") as fichier:
        entete = fichier.read(10)
    if len(entete) < 10 or not entete.startswith((b"GIF87a", b"GIF89a")):
        raise ValueError(f"pas un GIF : {chemin}")
    largeur = int.from_bytes(entete[6:8], "little")
    hauteur = int.from_bytes(entete[8:10], "little")
    verifier_taille(largeur, hauteur, chemin)
    rgba = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-f", "gif", "-i", f"file:{chemin}",
         "-fps_mode", "passthrough", "-frames:v", str(LECTURE_IMAGES_MAX),
         "-f", "rawvideo", "-pix_fmt", "rgba", "-"],
        check=True,
        capture_output=True,
        timeout=DELAI,
    ).stdout
    taille = largeur * hauteur * 4
    if len(rgba) % taille:
        raise ValueError(f"image illisible en entier : {chemin}")
    return [Image(largeur, hauteur, rgba[i : i + taille]) for i in range(0, len(rgba), taille)]
