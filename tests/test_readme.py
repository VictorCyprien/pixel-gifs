import re
import tomllib
import unittest
from pathlib import Path

from pixgif.controles import adresse, adresse_valide
from pixgif.format import HUMEURS

RACINE = Path(__file__).resolve().parent.parent
UUID = r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"


def lire(nom: str) -> str:
    return (RACINE / nom).read_text(encoding="utf-8")


class TestReadme(unittest.TestCase):
    def test_adresses_du_readme_sont_celles_du_script(self):
        texte = lire("README.md")
        for humeur in HUMEURS:
            with self.subTest(humeur):
                self.assertIn(adresse("runa", 1, humeur), texte)

    def test_pack_d_exemple_valide(self):
        blocs = re.findall(r"^```toml\n(.*?)^```$", lire("README.md"), re.MULTILINE | re.DOTALL)
        self.assertEqual(len(blocs), 1)
        config = tomllib.loads(blocs[0])
        self.assertEqual(config["personnage"], "Runa")
        pack = config["personnages"]["Runa"]
        self.assertEqual(set(pack), set(HUMEURS))
        for humeur, url in pack.items():
            with self.subTest(humeur):
                self.assertTrue(adresse_valide(url))
                self.assertEqual(url, adresse("runa", 1, humeur))

    def test_readme_sans_identifiant_pixellab(self):
        for nom in ("README.md", "runa/consignes.md"):
            with self.subTest(nom):
                self.assertNotRegex(lire(nom), UUID)
