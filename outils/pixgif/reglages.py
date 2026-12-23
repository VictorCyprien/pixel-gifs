"""Lecture et contrôle du fichier de réglages d'un personnage."""

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

from pixgif.format import CADRES, HUMEURS, IMAGES


class ErreurReglages(ValueError):
    pass


@dataclass(frozen=True)
class Accessoire:
    images: tuple[str, ...]
    tenue: int
    positions: tuple[tuple[int, int], ...]  # 16 entrées
    devant: tuple[bool, ...]  # 16 entrées


@dataclass(frozen=True)
class Humeur:
    animation: str
    ordre: tuple[int, ...]
    sprite: tuple[int, int]
    accessoires: tuple[Accessoire, ...]


@dataclass(frozen=True)
class Reglages:
    version: int
    cadre: int
    humeurs: dict[str, Humeur]


def chemin_source(dossier: Path, animation: str, n: int) -> Path:
    return dossier / "sources" / "animations" / animation / f"{n:02d}.png"


def chemin_accessoire(dossier: Path, nom: str) -> Path:
    return dossier / "accessoires" / f"{nom}.png"


# type() et non isinstance() : un booléen n'est pas un entier ici.
def _entier(valeur) -> bool:
    return type(valeur) is int


def _couple(valeur) -> bool:
    return isinstance(valeur, list) and len(valeur) == 2 and all(map(_entier, valeur))


# Un nom de fichier ou de dossier des réglages : ni point ni barre, pour ne pas sortir du personnage.
def _nom(valeur) -> bool:
    return isinstance(valeur, str) and re.fullmatch(r"[a-z0-9-]+", valeur) is not None


def _cles_connues(table: dict, *connues: str) -> None:
    for cle in table:
        if cle not in connues:
            raise ErreurReglages(f"clé inconnue : {cle}")


def _accessoire(dossier: Path, humeur: str, table: dict) -> Accessoire:
    _cles_connues(table, "images", "tenue", "positions", "devant")

    images = table.get("images")
    if not (isinstance(images, list) and images and all(map(_nom, images))):
        raise ErreurReglages(f"{humeur} : images absent ou invalide")
    for nom in images:
        if not chemin_accessoire(dossier, nom).is_file():
            raise ErreurReglages(f"{humeur} : accessoire introuvable : {nom}")

    tenue = table.get("tenue")
    if not (_entier(tenue) and tenue >= 1):
        raise ErreurReglages(f"{humeur} : tenue doit être un entier d'au moins 1")

    positions = table.get("positions")
    if not (isinstance(positions, list) and len(positions) in (1, IMAGES)):
        raise ErreurReglages(f"{humeur} : positions doit compter 1 ou 16 entrées")
    if not all(map(_couple, positions)):
        raise ErreurReglages(f"{humeur} : positions absent ou invalide")

    devant = table.get("devant")
    if type(devant) is bool:
        devant = [devant] * IMAGES
    if not (isinstance(devant, list) and len(devant) == IMAGES and all(type(d) is bool for d in devant)):
        raise ErreurReglages(f"{humeur} : devant doit être un booléen ou 16 booléens")

    return Accessoire(
        tuple(images),
        tenue,
        tuple(map(tuple, positions)) * (IMAGES // len(positions)),
        tuple(devant),
    )


def _humeur(dossier: Path, humeur: str, table: dict) -> Humeur:
    _cles_connues(table, "animation", "ordre", "sprite", "accessoires")

    animation = table.get("animation")
    if not _nom(animation):
        raise ErreurReglages(f"{humeur} : animation absent ou invalide")

    ordre = table.get("ordre")
    if not (isinstance(ordre, list) and len(ordre) == IMAGES):
        raise ErreurReglages(f"{humeur} : ordre doit compter 16 images")
    if not all(map(_entier, ordre)):
        raise ErreurReglages(f"{humeur} : ordre absent ou invalide")
    for n in ordre:
        if not chemin_source(dossier, animation, n).is_file():
            raise ErreurReglages(f"{humeur} : image {n} absente de l'animation")

    sprite = table.get("sprite")
    if not _couple(sprite):
        raise ErreurReglages(f"{humeur} : sprite absent ou invalide")

    accessoires = table.get("accessoires", [])
    if not (isinstance(accessoires, list) and all(isinstance(a, dict) for a in accessoires)):
        raise ErreurReglages(f"{humeur} : accessoires absent ou invalide")

    return Humeur(
        animation,
        tuple(ordre),
        tuple(sprite),
        tuple(_accessoire(dossier, humeur, a) for a in accessoires),
    )


def charger(dossier: Path) -> Reglages:
    """Lit <dossier>/reglages.toml et vérifie que les fichiers cités existent."""
    with open(dossier / "reglages.toml", "rb") as fichier:
        table = tomllib.load(fichier)
    _cles_connues(table, "version", "cadre", "humeurs")

    version = table.get("version")
    if not (_entier(version) and version >= 1):
        raise ErreurReglages("version doit être un entier d'au moins 1")
    cadre = table.get("cadre")
    if not (_entier(cadre) and cadre in CADRES):
        raise ErreurReglages("cadre doit valoir 80 ou 96")

    humeurs = table.get("humeurs")
    if not isinstance(humeurs, dict):
        raise ErreurReglages("humeurs absent ou invalide")
    for nom in humeurs:
        if nom not in HUMEURS:
            raise ErreurReglages(f"humeur inconnue : {nom}")

    return Reglages(version, cadre, {
        # Une humeur qui n'est pas une table se voit comme une table vide.
        nom: _humeur(dossier, nom, valeur if isinstance(valeur, dict) else {})
        for nom, valeur in humeurs.items()
    })
