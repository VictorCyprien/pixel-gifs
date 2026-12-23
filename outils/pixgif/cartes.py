"""Accessoires dessinés en cartes de pixels : une légende, une ligne vide, le dessin."""

import re

from pixgif.images import Image

LEGENDE = re.compile(r"(\S) = (?:#([0-9A-Fa-f]{6})|transparent)")


class ErreurCarte(ValueError):
    pass


def lire_carte(texte: str) -> Image:
    lignes = texte.splitlines()
    while lignes and not lignes[-1]:
        lignes.pop()
    coupure = lignes.index("") if "" in lignes else len(lignes)

    couleurs = {}
    for ligne in lignes[:coupure]:
        trouve = LEGENDE.fullmatch(ligne)
        if not trouve or not trouve[1].isprintable() or trouve[1] in couleurs:
            raise ErreurCarte(f"légende invalide : {ligne}")
        symbole, hexa = trouve.groups()
        couleurs[symbole] = bytes.fromhex(hexa + "FF") if hexa else bytes(4)

    dessin = lignes[coupure + 1 :]
    if not dessin:
        raise ErreurCarte("dessin vide")
    largeur = len(dessin[0])
    rgba = bytearray()
    for n, ligne in enumerate(dessin, 1):
        if len(ligne) != largeur:
            raise ErreurCarte(f"ligne {n} : largeur inégale")
        for symbole in ligne:
            if symbole not in couleurs:
                raise ErreurCarte(f"symbole inconnu : {symbole}")
            rgba += couleurs[symbole]
    return Image(largeur, len(dessin), bytes(rgba))
