"""Mesure d'un GIF, écarts au format et adresse publique."""

import re
from dataclasses import dataclass
from pathlib import Path

from pixgif.format import COMPTE, COULEURS_MAX, DEPOT, ECHELLE, HUMEURS, IMAGES, OCTETS_MAX
from pixgif.montage import lire_gif
from pixgif.reglages import Reglages

DUREE_CS = 200
TOLERANCE_CS = 2  # un délai de 12,5 cs n'existe pas dans un GIF
ADRESSE_MAX = 256


@dataclass(frozen=True)
class Mesure:
    cote: int
    images: int
    duree_cs: int
    boucle_infinie: bool
    couleurs: int
    octets: int


def _delais_et_boucle(chemin: Path) -> tuple[int, bool]:
    """Parcourt les blocs du GIF : somme des délais en centièmes, et boucle infinie ou non."""
    octets = chemin.read_bytes()
    position = 0

    def lire(n: int) -> bytes:
        nonlocal position
        morceau = octets[position : position + n]
        if len(morceau) < n:
            raise ValueError(f"GIF tronqué : {chemin}")
        position += n
        return morceau

    def sous_blocs() -> list[bytes]:
        blocs = []
        while taille := lire(1)[0]:
            blocs.append(lire(taille))
        return blocs

    def passer_palette(drapeaux: int) -> None:
        if drapeaux & 0x80:
            lire(3 * 2 ** ((drapeaux & 7) + 1))

    if lire(6) not in (b"GIF87a", b"GIF89a"):
        raise ValueError(f"pas un GIF : {chemin}")
    passer_palette(lire(7)[4])

    duree, infinie = 0, False
    while (marque := lire(1)) != b";":
        if marque == b"!":
            etiquette = lire(1)[0]
            blocs = sous_blocs()
            if etiquette == 0xF9 and blocs and len(blocs[0]) == 4:
                duree += int.from_bytes(blocs[0][1:3], "little")
            elif etiquette == 0xFF and blocs[:1] == [b"NETSCAPE2.0"]:
                infinie = blocs[1:2] == [b"\x01\x00\x00"]
        elif marque == b",":
            passer_palette(lire(9)[8])
            lire(1)  # taille minimale des codes LZW
            sous_blocs()
        else:
            raise ValueError(f"GIF abîmé : {chemin}")
    return duree, infinie


def mesurer(chemin: Path) -> Mesure:
    # Le parcours des blocs passe d'abord : un fichier abîmé est refusé avant ffmpeg.
    duree, infinie = _delais_et_boucle(chemin)
    images = lire_gif(chemin)
    if not images or images[0].largeur != images[0].hauteur:
        raise ValueError(f"GIF pas carré : {chemin}")
    couleurs = set().union(*(memoryview(image.rgba).cast("I") for image in images))
    return Mesure(
        images[0].largeur, len(images), duree, infinie, len(couleurs), chemin.stat().st_size
    )


def ecarts(humeur: str, mesure: Mesure, cadre: int, octets_max: int = OCTETS_MAX) -> list[str]:
    trouves = []
    if mesure.cote != cadre * ECHELLE:
        trouves.append(f"{humeur} : côté {mesure.cote}, attendu {cadre * ECHELLE}")
    if mesure.images != IMAGES:
        trouves.append(f"{humeur} : {mesure.images} images, attendu {IMAGES}")
    if abs(mesure.duree_cs - DUREE_CS) > TOLERANCE_CS:
        trouves.append(f"{humeur} : durée {mesure.duree_cs} cs, attendu {DUREE_CS}")
    if not mesure.boucle_infinie:
        trouves.append(f"{humeur} : boucle finie")
    if mesure.couleurs > COULEURS_MAX:
        trouves.append(f"{humeur} : {mesure.couleurs} couleurs, {COULEURS_MAX} au plus")
    if mesure.octets > octets_max:
        trouves.append(f"{humeur} : {mesure.octets} octets, {octets_max} au plus")
    return trouves


def adresse(personnage: str, version: int, humeur: str) -> str:
    """L'adresse publique d'un GIF, au tag <personnage>-v<version>."""
    if not re.fullmatch(r"[a-z0-9-]+", personnage):
        raise ValueError(f"nom de personnage invalide : {personnage!r}")
    if version < 1:
        raise ValueError(f"version invalide : {version}")
    if humeur not in HUMEURS:
        raise ValueError(f"humeur inconnue : {humeur}")
    return (
        f"https://raw.githubusercontent.com/{COMPTE}/{DEPOT}/"
        f"{personnage}-v{version}/{personnage}/{humeur}.gif"
    )


def adresse_valide(url: str) -> bool:
    """La règle de 16.4."""
    return (
        len(url) <= ADRESSE_MAX
        and all("!" <= c <= "~" for c in url)
        # Une lettre ou un chiffre après https://, et pas de @ avant le chemin.
        and re.fullmatch(r"https://[A-Za-z0-9][^/?#@]*([/?#].*)?", url) is not None
    )


def controler(
    dossier: Path,
    reglages: Reglages,
    humeurs: tuple[str, ...] = HUMEURS,
    sortie: Path | None = None,
) -> list[str]:
    """Les écarts des GIF d'un personnage, lus dans `sortie` s'il est donné."""
    personnage = dossier.resolve().name
    trouves = []
    for humeur in humeurs:
        # Sans ses réglages, un GIF en place n'a pas été remonté : il ne compte pas.
        if humeur not in reglages.humeurs:
            trouves.append(f"{humeur} : absente des réglages")
            continue
        chemin = (sortie or dossier) / f"{humeur}.gif"
        if not chemin.is_file():
            trouves.append(f"{humeur}.gif absent")
            continue
        trouves += ecarts(humeur, mesurer(chemin), reglages.cadre)
        try:
            valide = adresse_valide(adresse(personnage, reglages.version, humeur))
        except ValueError:
            valide = False
        if not valide:
            trouves.append(f"{humeur} : adresse invalide")
    return trouves
