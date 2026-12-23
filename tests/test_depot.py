import re
import unittest
from pathlib import Path

from pixgif.controles import controler
from pixgif.reglages import charger

RACINE = Path(__file__).resolve().parent.parent
UUID = r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
SUFFIXES = {".md", ".txt", ".toml", ".py"}
HORS = {".git", "planches", "__pycache__"}


class TestDepot(unittest.TestCase):
    def test_aucun_identifiant_dans_les_fichiers_texte(self):
        # Un identifiant PixelLab ouvre les téléchargements du compte sans autre clé.
        fichiers = [
            f for f in sorted(RACINE.rglob("*"))
            if f.suffix in SUFFIXES and f.is_file() and HORS.isdisjoint(f.relative_to(RACINE).parts)
        ]
        self.assertIn(RACINE / "runa" / "consignes.md", fichiers)
        for fichier in fichiers:
            nom = str(fichier.relative_to(RACINE))
            with self.subTest(nom):
                # assertIsNone : le message ne doit pas recopier le fichier entier.
                self.assertIsNone(
                    re.search(UUID, fichier.read_text(encoding="utf-8")), f"identifiant dans {nom}"
                )

    def test_les_gif_de_runa_sont_conformes(self):
        runa = RACINE / "runa"
        self.assertEqual(controler(runa, charger(runa)), [])


if __name__ == "__main__":
    unittest.main()
