import shutil
import subprocess
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from pixgif.controles import adresse, adresse_valide, controler, ecarts, mesurer
from pixgif.format import HUMEURS
from pixgif.images import unie
from pixgif.montage import composer, ecrire_gif
from pixgif.reglages import charger
from tests.aides import fabriquer
from tests.test_montage import monter

QUATRE = tuple(h for h in HUMEURS if h != "pilote")


class TestMesure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temporaire = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporaire.cleanup)
        cls.racine = Path(temporaire.name)
        cls.dossier = fabriquer(cls.racine)
        cls.reglages = charger(cls.dossier)
        cls.images = composer(cls.dossier, cls.reglages, "dort")
        cls.gif = cls.racine / "conforme.gif"
        ecrire_gif(cls.images, cls.gif)
        cls.m = mesurer(cls.gif)

    def quatre_gif(self, nom: str) -> Path:
        sortie = self.racine / nom
        sortie.mkdir()
        for humeur in QUATRE:
            shutil.copy(self.gif, sortie / f"{humeur}.gif")
        return sortie

    def test_gif_conforme_sans_ecart(self):
        m = self.m
        self.assertEqual((m.cote, m.images, m.boucle_infinie), (768, 16, True))
        couleurs = {i.rgba[k : k + 4] for i in self.images for k in range(0, len(i.rgba), 4)}
        self.assertEqual(m.couleurs, len(couleurs))
        self.assertLessEqual(m.couleurs, 64)
        self.assertEqual(m.octets, self.gif.stat().st_size)
        self.assertEqual(ecarts("dort", m, 96), [])

    def test_duree_toleree_a_deux_centiemes(self):
        for duree in (198, 202):
            self.assertEqual(ecarts("dort", replace(self.m, duree_cs=duree), 96), [])
        for duree in (197, 203):
            self.assertEqual(
                ecarts("dort", replace(self.m, duree_cs=duree), 96),
                [f"dort : durée {duree} cs, attendu 200"],
            )

    def test_chaque_ecart_a_son_message(self):
        for change, message in (
            ({"cote": 640}, "dort : côté 640, attendu 768"),
            ({"images": 15}, "dort : 15 images, attendu 16"),
            ({"boucle_infinie": False}, "dort : boucle finie"),
            ({"couleurs": 65}, "dort : 65 couleurs, 64 au plus"),
            ({"octets": 500_001}, "dort : 500001 octets, 500000 au plus"),
        ):
            with self.subTest(change):
                self.assertEqual(ecarts("dort", replace(self.m, **change), 96), [message])

    def test_gif_trop_lourd_vu_echouer(self):
        self.assertEqual(
            ecarts("dort", self.m, 96, octets_max=10),
            [f"dort : {self.m.octets} octets, 10 au plus"],
        )

    def test_boucle_finie_lue_dans_le_fichier(self):
        finie = self.racine / "finie.gif"
        subprocess.run(
            ["ffmpeg", "-nostdin", "-v", "error", "-f", "gif", "-i", f"file:{self.gif}",
             "-loop", "1", f"file:{finie}"],
            check=True, capture_output=True, timeout=60,
        )
        self.assertFalse(mesurer(finie).boucle_infinie)

    def test_mesurer_refuse_un_fichier_abime(self):
        contenu = self.gif.read_bytes()
        abime = self.racine / "abime.gif"
        for nom, octets in (
            ("étranger", b"pas un GIF du tout"),
            ("en-tête seul", contenu[:13]),
            ("coupé", contenu[: len(contenu) // 2]),
            ("sans fin", contenu[:-1]),
        ):
            with self.subTest(nom):
                abime.write_bytes(octets)
                with self.assertRaisesRegex(ValueError, "abime.gif"):
                    mesurer(abime)

    def test_mesurer_refuse_un_gif_pas_carre(self):
        chemin = self.racine / "large.gif"
        ecrire_gif([unie(10, 8, (200, 0, 0, 255))], chemin)
        with self.assertRaisesRegex(ValueError, "^GIF pas carré : "):
            mesurer(chemin)

    def test_humeur_absente_vue_echouer(self):
        sortie = self.quatre_gif("quatre")
        self.assertEqual(
            controler(self.dossier, self.reglages, sortie=sortie), ["pilote.gif absent"]
        )

    def test_humeur_retiree_des_reglages_malgre_son_vieux_gif(self):
        sortie = self.quatre_gif("vieux")
        shutil.copy(self.gif, sortie / "pilote.gif")
        humeurs = {h: v for h, v in self.reglages.humeurs.items() if h != "pilote"}
        sans = replace(self.reglages, humeurs=humeurs)
        for present in (True, False):
            with self.subTest(present=present):
                if not present:
                    (sortie / "pilote.gif").unlink()
                self.assertEqual(
                    controler(self.dossier, sans, sortie=sortie),
                    ["pilote : absente des réglages"],
                )

    def test_controler_signale_une_adresse_invalide(self):
        sortie = self.quatre_gif("nom-hors-regle")
        for nom in ("Essai", "a" * 200):
            with self.subTest(nom):
                self.assertEqual(
                    controler(self.racine / nom, self.reglages, ("dort",), sortie),
                    ["dort : adresse invalide"],
                )


class TestAdresse(unittest.TestCase):
    def test_adresse_de_runa(self):
        self.assertEqual(
            adresse("runa", 1, "reflechit"),
            "https://raw.githubusercontent.com/VictorCyprien/pixel-gifs/runa-v1/runa/reflechit.gif",
        )

    def test_adresse_refuse_un_nom_hors_regle(self):
        for arguments in (
            ("Runa", 1, "dort"), ("ru na", 1, "dort"), ("rûna", 1, "dort"), ("", 1, "dort"),
            ("runa", 0, "dort"), ("runa", 1, "defaut"),
        ):
            with self.subTest(arguments), self.assertRaises(ValueError):
                adresse(*arguments)

    def test_adresse_de_257_caracteres_refusee(self):
        base = "https://exemple.org/"
        self.assertTrue(adresse_valide(base + "a" * (256 - len(base))))
        self.assertFalse(adresse_valide(base + "a" * (257 - len(base))))

    def test_regle_de_16_4(self):
        for url in (
            "http://a.b/x", "https:///x", "https://u@a.b/x", "https://a.b/é", "https://a.b/x y",
        ):
            with self.subTest(url):
                self.assertFalse(adresse_valide(url))
        self.assertTrue(adresse_valide("https://a.b/x@y"))


class TestMonterControle(unittest.TestCase):
    def setUp(self):
        temporaire = tempfile.TemporaryDirectory()
        self.addCleanup(temporaire.cleanup)
        self.racine = Path(temporaire.name)

    def test_monter_sort_en_1_sur_un_ecart(self):
        r = monter(fabriquer(self.racine, humeurs=QUATRE))
        self.assertEqual(
            (r.returncode, r.stdout, r.stderr), (1, "", "pilote : absente des réglages\n")
        )

    def test_montage_complet_refuse_une_table_d_humeurs_vide(self):
        d = fabriquer(self.racine, humeurs=())
        (d / "reglages.toml").write_text("version = 1\ncadre = 96\n[humeurs]\n", encoding="utf-8")
        r = monter(d)
        attendu = "".join(f"{h} : absente des réglages\n" for h in HUMEURS)
        self.assertEqual((r.returncode, r.stdout, r.stderr), (1, "", attendu))

    def test_monter_annonce_les_gif_conformes(self):
        d = fabriquer(self.racine, humeurs=("reflechit", "dort"))
        r = monter(d, "--sortie", self.racine / "sortie", "--cadre", "80")
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "2 GIF conformes\n", ""))
