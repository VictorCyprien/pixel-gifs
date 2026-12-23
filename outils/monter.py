"""Monte les GIF d'un personnage à partir de ses sources et de ses réglages, puis les contrôle."""

import argparse
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

from pixgif.controles import controler
from pixgif.format import CADRES, HUMEURS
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
    if not arguments.personnage.is_dir():
        print(f"dossier de personnage introuvable : {arguments.personnage}", file=sys.stderr)
        return 1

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
        # Un personnage complet a cinq GIF ; un montage partiel ne répond que des siens.
        humeurs = tuple(montages) if arguments.sortie or arguments.humeur else HUMEURS
        attendus = replace(reglages, cadre=arguments.cadre or reglages.cadre)
        ecarts = controler(arguments.personnage, attendus, humeurs, sortie)
    except subprocess.CalledProcessError as erreur:
        print(erreur.stderr.decode(errors="replace").strip(), file=sys.stderr)
        return 1
    except subprocess.TimeoutExpired as erreur:
        print(f"{erreur.cmd[0]} : délai de {erreur.timeout:g} s dépassé", file=sys.stderr)
        return 1
    # ValueError : ErreurReglages, ErreurMontage, TOML mal écrit ; OSError : fichier illisible.
    except (ValueError, OSError) as erreur:
        print(erreur, file=sys.stderr)
        return 1
    for ecart in ecarts:
        print(ecart, file=sys.stderr)
    if ecarts:
        return 1
    print(f"{len(humeurs)} GIF conformes")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
