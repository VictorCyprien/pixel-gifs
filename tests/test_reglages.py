import tempfile
import unittest
from pathlib import Path

from pixgif.reglages import Accessoire, ErreurReglages, Humeur, Reglages, charger
from tests.aides import fabriquer, texte_reglages

ORDRE = "ordre = [0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3]"


class TestReglages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temporaire = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporaire.cleanup)
        cls.dossier = fabriquer(Path(temporaire.name), humeurs=("reflechit",))

    def charger_texte(self, texte: str) -> Reglages:
        (self.dossier / "reglages.toml").write_text(texte, encoding="utf-8")
        return charger(self.dossier)

    def test_reglages_valides_etendus(self):
        r = self.charger_texte(texte_reglages(("reflechit",)))
        self.assertEqual(r, Reglages(1, 96, {"reflechit": Humeur(
            "essai", (0, 1, 2, 3) * 4, (44, 44),
            (Accessoire(("a-0", "a-1"), 4, ((2, 2),) * 16, (True,) * 16),),
        )}))

    def test_seize_positions_coordonnees_negatives_et_sans_accessoire(self):
        texte = texte_reglages(("reflechit",)).replace("[[2, 2]]", str([[i, -i] for i in range(16)]))
        texte = texte.replace("devant = true", "devant = [" + "true, false, " * 8 + "]")
        (accessoire,) = self.charger_texte(texte).humeurs["reflechit"].accessoires
        self.assertEqual(accessoire.positions, tuple((i, -i) for i in range(16)))
        self.assertEqual(accessoire.devant, (True, False) * 8)
        sans = texte_reglages(("dort",)).split("[[")[0].replace("[44, 44]", "[-4, -4]")
        self.assertEqual(
            self.charger_texte(sans).humeurs["dort"], Humeur("essai", (0, 1, 2, 3) * 4, (-4, -4), ())
        )

    def test_noms_de_fichier_hors_du_dossier_refuses(self):
        # Les fichiers visés existent : seul le nom doit les faire refuser.
        png = (self.dossier / "accessoires" / "a-0.png").read_bytes()
        (self.dossier / "x.png").write_bytes(png)
        voisin = self.dossier / "sources" / "x"
        voisin.mkdir(exist_ok=True)
        for n in range(4):
            (voisin / f"{n:02d}.png").write_bytes(png)
        valide = texte_reglages(("reflechit",))
        cas = (
            ('animation = "essai"', 'animation = "../x"', "animation"),
            ('animation = "essai"', f'animation = "{voisin}"', "animation"),
            ('"a-1"', '"../x"', "images"),
            ('"a-1"', f'"{self.dossier / "x"}"', "images"),
        )
        for avant, apres, cle in cas:
            with self.subTest(apres):
                with self.assertRaises(ErreurReglages) as contexte:
                    self.charger_texte(valide.replace(avant, apres))
                self.assertEqual(str(contexte.exception), f"reflechit : {cle} absent ou invalide")

    def test_reglages_refuses(self):
        valide = texte_reglages(("reflechit",))
        cas = [
            ("version = 1", "version = 0", "version doit être un entier d'au moins 1"),
            ("version = 1", "version = true", "version doit être un entier d'au moins 1"),
            ("version = 1\n", "", "version doit être un entier d'au moins 1"),
            ("cadre = 96", "cadre = 88", "cadre doit valoir 80 ou 96"),
            ("cadre = 96", "cadre = 96.0", "cadre doit valoir 80 ou 96"),
            ("cadre = 96", "cadre = 96\ncouleur = 1", "clé inconnue : couleur"),
            ("sprite =", "vitesse = 2\nsprite =", "clé inconnue : vitesse"),
            ("tenue = 4", "tenue = 4\nangle = 3", "clé inconnue : angle"),
            ("[humeurs.reflechit]", "[humeurs.danse]\n[humeurs.reflechit]", "humeur inconnue : danse"),
            (ORDRE, "ordre = [0, 1]", "reflechit : ordre doit compter 16 images"),
            (ORDRE, "", "reflechit : ordre doit compter 16 images"),
            (ORDRE, ORDRE.replace("[0,", '["0",'), "reflechit : ordre absent ou invalide"),
            (ORDRE, ORDRE.replace("[0,", "[7,"), "reflechit : image 7 absente de l'animation"),
            (ORDRE, ORDRE.replace("[0,", "[-1,"), "reflechit : image -1 absente de l'animation"),
            ('"a-1"', '"a-9"', "reflechit : accessoire introuvable : a-9"),
            ("[[2, 2]]", "[[2, 2], [3, 3]]", "reflechit : positions doit compter 1 ou 16 entrées"),
            ("positions = [[2, 2]]", "", "reflechit : positions doit compter 1 ou 16 entrées"),
            ("[[2, 2]]", "[[2]]", "reflechit : positions absent ou invalide"),
            ("devant = true", "devant = [true]", "reflechit : devant doit être un booléen ou 16 booléens"),
            ("devant = true", "devant = 1", "reflechit : devant doit être un booléen ou 16 booléens"),
            ("tenue = 4", "tenue = 0", "reflechit : tenue doit être un entier d'au moins 1"),
            ("tenue = 4\n", "", "reflechit : tenue doit être un entier d'au moins 1"),
            ('animation = "essai"\n', "", "reflechit : animation absent ou invalide"),
            ('animation = "essai"', "animation = 3", "reflechit : animation absent ou invalide"),
            ("sprite = [44, 44]\n", "", "reflechit : sprite absent ou invalide"),
            ("[44, 44]", "[44, 4.5]", "reflechit : sprite absent ou invalide"),
            ('images = ["a-0", "a-1"]\n', "", "reflechit : images absent ou invalide"),
            ('["a-0", "a-1"]', "[]", "reflechit : images absent ou invalide"),
        ]
        textes = [(valide.replace(avant, apres), message) for avant, apres, message in cas]
        entete = "version = 1\ncadre = 96\n"
        textes += [
            (entete, "humeurs absent ou invalide"),
            (entete + "humeurs = 3", "humeurs absent ou invalide"),
            (entete + "[humeurs]\nreflechit = 3", "reflechit : animation absent ou invalide"),
            (
                valide.split("[[")[0] + "accessoires = 3",
                "reflechit : accessoires absent ou invalide",
            ),
        ]
        for texte, message in textes:
            with self.subTest(message=message, texte=texte):
                with self.assertRaises(ErreurReglages) as contexte:
                    self.charger_texte(texte)
                self.assertEqual(str(contexte.exception), message)
