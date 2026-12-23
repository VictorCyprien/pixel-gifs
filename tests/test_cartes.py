import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from pixgif.cartes import ErreurCarte, lire_carte
from pixgif.images import lire_png, pixel

RACINE = Path(__file__).resolve().parent.parent
DESSINER = RACINE / "outils" / "dessiner.py"

CARTE = """\
. = transparent
n = #0F0A21
o = #f79932

.n.
non
"""


def dessiner(*cartes, **options) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(DESSINER), *map(str, cartes)],
        stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60, **options,
    )


class TestCartes(unittest.TestCase):
    def test_carte_lue(self):
        image = lire_carte(CARTE)
        self.assertEqual((image.largeur, image.hauteur), (3, 2))
        vide, nuit, orange = (0, 0, 0, 0), (15, 10, 33, 255), (247, 153, 50, 255)
        attendus = ((vide, nuit, vide), (nuit, orange, nuit))
        for y, ligne in enumerate(attendus):
            for x, couleur in enumerate(ligne):
                self.assertEqual(pixel(image, x, y), couleur, (x, y))
        # La casse compte, et les lignes vides de fin sont ignorées.
        casse = lire_carte("o = #000001\nO = #000002\n\noO\n\n\n")
        self.assertEqual(casse.rgba, bytes((0, 0, 1, 255, 0, 0, 2, 255)))

    def test_cartes_refusees(self):
        legende = "a = #000000\n"
        cas = (
            (legende + "\naa\naaa\n", "ligne 2 : largeur inégale"),
            (legende + "\naa\n\naa\n", "ligne 2 : largeur inégale"),
            (legende + "\nab\n", "symbole inconnu : b"),
            (legende + "\na a\n", "symbole inconnu :  "),
            ("a = #12345\n\na\n", "légende invalide : a = #12345"),
            ("ab = #000000\n\na\n", "légende invalide : ab = #000000"),
            ("a=#000000\n\na\n", "légende invalide : a=#000000"),
            ("\x01 = #000000\n\na\n", "légende invalide : \x01 = #000000"),
            (legende + "a = transparent\n\na\n", "légende invalide : a = transparent"),
            (legende, "dessin vide"),
            (legende + "\n\n\n", "dessin vide"),
            ("", "dessin vide"),
        )
        for texte, message in cas:
            with self.subTest(texte=texte):
                with self.assertRaises(ErreurCarte) as contexte:
                    lire_carte(texte)
                self.assertEqual(str(contexte.exception), message)

    def test_dessiner_ecrit_le_png(self):
        with tempfile.TemporaryDirectory() as dossier:
            cartes = [Path(dossier) / "rune-0.txt", Path(dossier) / "rune-1.txt"]
            cartes[0].write_text(CARTE, encoding="utf-8")
            cartes[1].write_text("a = #010203\n\na\n", encoding="utf-8")
            resultat = dessiner(*cartes)
            self.assertEqual((resultat.returncode, resultat.stderr), (0, ""))
            for carte in cartes:
                self.assertEqual(
                    lire_png(carte.with_suffix(".png")),
                    lire_carte(carte.read_text(encoding="utf-8")),
                )

    def test_dessiner_refuse_sans_rien_ecrire(self):
        with tempfile.TemporaryDirectory() as dossier:
            bonne = Path(dossier) / "bonne.txt"
            bonne.write_text(CARTE, encoding="utf-8")
            fausse = Path(dossier) / "fausse.txt"
            fausse.write_text("a = #000000\n\nb\n", encoding="utf-8")
            absente = Path(dossier) / "absente.txt"
            for carte, message in ((fausse, "symbole inconnu : b"), (absente, "No such file")):
                with self.subTest(carte=carte.name):
                    resultat = dessiner(bonne, carte)
                    self.assertEqual(resultat.returncode, 1)
                    self.assertTrue(resultat.stderr.startswith(f"{carte} : {message}"), resultat.stderr)
                    self.assertNotIn("Traceback", resultat.stderr)
                    self.assertEqual(list(Path(dossier).glob("*.png")), [])

    def test_dessiner_sur_echec_de_ffmpeg(self):
        with tempfile.TemporaryDirectory() as dossier:
            # Un faux ffmpeg qui écrit la première image et échoue à la seconde.
            faux = Path(dossier) / "ffmpeg"
            faux.write_text(
                f"#!{sys.executable}\n"
                "import pathlib, sys\n"
                f"temoin = pathlib.Path({str(Path(dossier) / 'temoin')!r})\n"
                "if temoin.exists():\n"
                "    sys.exit('panne')\n"
                "temoin.touch()\n"
                "pathlib.Path(sys.argv[-1].removeprefix('file:')).touch()\n",
                encoding="utf-8",
            )
            faux.chmod(0o755)
            cartes = [Path(dossier) / "a.txt", Path(dossier) / "b.txt"]
            for carte in cartes:
                carte.write_text(CARTE, encoding="utf-8")
            resultat = dessiner(*cartes, env={**os.environ, "PATH": dossier})
            self.assertEqual((resultat.returncode, resultat.stderr), (1, f"{cartes[1]} : panne\n"))
            self.assertEqual(list(Path(dossier).glob("*.png")), [])

    def test_chaque_png_d_accessoire_suit_sa_carte(self):
        for carte in sorted(RACINE.glob("*/accessoires/*.txt")):
            nom = str(carte.relative_to(RACINE))
            with self.subTest(carte=nom):
                png = carte.with_suffix(".png")
                self.assertTrue(png.is_file(), f"{nom} : PNG manquant")
                self.assertEqual(
                    lire_png(png),
                    lire_carte(carte.read_text(encoding="utf-8")),
                    f"{nom} : le PNG diffère de la carte",
                )


if __name__ == "__main__":
    unittest.main()
