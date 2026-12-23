"""Tire le PNG de chaque carte de pixels, à côté d'elle."""

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from pixgif.cartes import lire_carte
from pixgif.images import ecrire_png


def principal() -> int:
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("cartes", type=Path, nargs="+", metavar="carte", help="carte .txt")
    arguments = analyseur.parse_args()

    try:
        # Toutes les cartes sont lues avant la première écriture : une faute n'écrit aucun PNG.
        images = []
        for carte in arguments.cartes:
            images.append((carte, lire_carte(carte.read_text(encoding="utf-8"))))
        # Les PNG ne rejoignent les cartes qu'une fois tous écrits : un échec de ffmpeg non plus.
        with tempfile.TemporaryDirectory() as tampon:
            prets = []
            for n, (carte, image) in enumerate(images):
                pret = Path(tampon) / f"{n}.png"
                ecrire_png(image, pret)
                prets.append((pret, carte))
            for pret, carte in prets:
                shutil.move(pret, carte.with_suffix(".png"))
    except subprocess.CalledProcessError as erreur:
        print(f"{carte} : {erreur.stderr.decode(errors='replace').strip()}", file=sys.stderr)
        return 1
    except subprocess.TimeoutExpired as erreur:
        print(f"{carte} : délai de {erreur.timeout:g} s dépassé", file=sys.stderr)
        return 1
    except OSError as erreur:
        print(f"{carte} : {erreur.strerror or erreur}", file=sys.stderr)
        return 1
    # ErreurCarte, et le texte qui n'est pas de l'UTF-8.
    except ValueError as erreur:
        print(f"{carte} : {erreur}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(principal())
