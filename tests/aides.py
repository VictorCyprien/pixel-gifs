"""Fabrique un personnage d'essai dans un dossier temporaire."""

from pathlib import Path

from pixgif.format import HUMEURS
from pixgif.images import Image, ecrire_png, unie

SOURCES = ((200, 0, 0, 255), (0, 200, 0, 255), (0, 0, 200, 255), (200, 200, 0, 255))
ACCESSOIRES = ((255, 255, 255, 255), (0, 200, 200, 255))

HUMEUR = """
[humeurs.{humeur}]
animation = "essai"
ordre = [0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3]
sprite = [44, 44]

[[humeurs.{humeur}.accessoires]]
images = ["a-0", "a-1"]
tenue = 4
positions = [[2, 2]]
devant = true
"""


def texte_reglages(humeurs=HUMEURS) -> str:
    return "version = 1\ncadre = 96\n" + "".join(HUMEUR.format(humeur=h) for h in humeurs)


def fabriquer(racine: Path, humeurs=HUMEURS) -> Path:
    """Crée racine/essai : 4 sources unies de 8 × 8, 2 accessoires de 2 × 2, les réglages."""
    dossier = racine / "essai"
    animation = dossier / "sources" / "animations" / "essai"
    animation.mkdir(parents=True)
    (dossier / "accessoires").mkdir()
    for n, couleur in enumerate(SOURCES):
        ecrire_png(unie(8, 8, couleur), animation / f"{n:02d}.png")
    for n, couleur in enumerate(ACCESSOIRES):
        ecrire_png(unie(2, 2, couleur), dossier / "accessoires" / f"a-{n}.png")
    (dossier / "reglages.toml").write_text(texte_reglages(humeurs), encoding="utf-8")
    return dossier


def centree(cote: int, centre: int, couleur: tuple[int, int, int, int]) -> Image:
    """Image transparente avec un carré opaque de côté `centre` au milieu."""
    debut = (cote - centre) // 2
    dedans = range(debut, debut + centre)
    return Image(cote, cote, b"".join(
        bytes(couleur if x in dedans and y in dedans else (0, 0, 0, 0))
        for y in range(cote) for x in range(cote)
    ))
