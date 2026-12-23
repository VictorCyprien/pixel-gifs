"""Monte les GIF d'un personnage à partir de ses sources et de ses réglages."""

import argparse
import subprocess
import sys
from pathlib import Path

from pixgif.format import CADRES
from pixgif.montage import composer, ecrire_gif
from pixgif.reglages import charger


def principal() -> int:
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("personnage", type=Path, help="dossier du personnage")
    analyseur.add_argument("--humeur", action="append", help="humeur à monter (répétable)")
    analyseur.add_argument("--cadre", type=int, choices=CADRES)
    analyseur.add_argument("--sortie", type=Path, help="dossier des GIF (défaut : le personnage)")
    arguments = analyseur.parse_args()
    sortie = arguments.sortie or arguments.personnage

    try:
        reglages = charger(arguments.personnage)
        # Tout est composé avant la première écriture : une faute n'écrit aucun GIF.
        montages = {
            humeur: composer(arguments.personnage, reglages, humeur, arguments.cadre)
            for humeur in arguments.humeur or reglages.humeurs
        }
        sortie.mkdir(parents=True, exist_ok=True)
        for humeur, images in montages.items():
            ecrire_gif(images, sortie / f"{humeur}.gif")
    except subprocess.CalledProcessError as erreur:
        print(erreur.stderr.decode(errors="replace").strip(), file=sys.stderr)
        return 1
    # ValueError : ErreurReglages, ErreurMontage, TOML mal écrit ; OSError : fichier illisible.
    except (ValueError, OSError) as erreur:
        print(erreur, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(principal())
