import re
import tomllib
import unittest
from pathlib import Path

from pixgif.controles import adresse, adresse_valide
from pixgif.format import HUMEURS

RACINE = Path(__file__).resolve().parent.parent


def lire(nom: str) -> str:
    return (RACINE / nom).read_text(encoding="utf-8")


class TestReadme(unittest.TestCase):
    def test_adresses_du_readme_sont_celles_du_script(self):
        texte = lire("README.md")
        for humeur in HUMEURS:
            with self.subTest(humeur):
                # Une fois dans le tableau, une fois dans le pack : une faute d'un côté se voit.
                self.assertEqual(texte.count(adresse("runa", 1, humeur)), 2)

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
