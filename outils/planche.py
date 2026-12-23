"""Écrit une planche de choix sous planches/ et imprime le chemin de la page."""

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from pixgif.planches import page, preparer_animations, preparer_finale, preparer_sprites


def lire_tailles(texte: str) -> tuple[int, ...]:
    try:
        tailles = tuple(int(t) for t in texte.split(","))
    except ValueError:
        tailles = (0,)
    if min(tailles) <= 0:
        raise argparse.ArgumentTypeError(f"entiers positifs séparés par des virgules : {texte!r}")
    return tailles


def principal() -> int:
    commun = argparse.ArgumentParser(add_help=False)
    commun.add_argument("--tailles", type=lire_tailles, default="120,90,60",
                        help="côtés en pixels (défaut : %(default)s)")
    analyseur = argparse.ArgumentParser(description=__doc__)
    commandes = analyseur.add_subparsers(dest="commande", required=True)
    sprites = commandes.add_parser("sprites", parents=[commun], help="des sprites candidats")
    sprites.add_argument("pngs", type=Path, nargs="*", metavar="png")
    for nom, aide in (("animations", "les animations brutes"), ("finale", "les GIF finaux")):
        commande = commandes.add_parser(nom, parents=[commun], help=aide)
        commande.add_argument("personnage", type=Path, help="dossier du personnage")
    arguments = analyseur.parse_args()

    try:
        if arguments.commande == "sprites":
            nom, titre, note = "sprites", "Sprites candidats", "Choisir un sprite."
            preparer, sujet = preparer_sprites, arguments.pngs
        else:
            sujet = arguments.personnage
            if not sujet.is_dir():
                print(f"dossier de personnage introuvable : {sujet}", file=sys.stderr)
                return 1
            personnage = sujet.resolve().name
            nom = f"{arguments.commande}-{personnage}"
            if arguments.commande == "animations":
                titre, note = f"Animations de {personnage}", "Aperçus sur fond uni, sans le décor."
                preparer = preparer_animations
            else:
                titre, note = f"GIF de {personnage}", "Les GIF tels qu'ils seront publiés."
                preparer = preparer_finale

        planches = Path("planches").resolve()
        chemin = planches / f"{nom}.html"
        # Tout est préparé à part : une faute ne touche pas à la planche précédente.
        with tempfile.TemporaryDirectory() as tampon:
            images = Path(tampon) / nom
            images.mkdir()
            html = page(titre, note, preparer(sujet, images), arguments.tailles)
            planches.mkdir(exist_ok=True)
            shutil.rmtree(planches / nom, ignore_errors=True)
            shutil.move(images, planches / nom)
        chemin.write_text(html, encoding="utf-8")
    except subprocess.CalledProcessError as erreur:
        print(erreur.stderr.decode(errors="replace").strip(), file=sys.stderr)
        return 1
    except subprocess.TimeoutExpired as erreur:
        print(f"{erreur.cmd[0]} : délai de {erreur.timeout:g} s dépassé", file=sys.stderr)
        return 1
    # ValueError : ErreurPlanche, fichier qui n'est pas un PNG ; OSError : fichier illisible.
    except (ValueError, OSError) as erreur:
        print(erreur, file=sys.stderr)
        return 1
    print(chemin)
    return 0


if __name__ == "__main__":
    sys.exit(principal())
