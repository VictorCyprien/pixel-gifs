import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

import monter as commande
from pixgif.controles import mesurer
from pixgif.decor import CLAIR, SOMBRE, grille
from pixgif.format import HUMEURS
from pixgif.images import Image, ecrire_png, pixel, unie
from pixgif.montage import ErreurMontage, composer, ecrire_gif, lire_gif
from pixgif.reglages import charger
from tests.aides import ACCESSOIRES, SOURCES, centree, fabriquer, texte_reglages

MONTER = Path(__file__).resolve().parent.parent / "outils" / "monter.py"


def monter(*arguments) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(MONTER), *map(str, arguments)],
        stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60,
    )


class Personnage(unittest.TestCase):
    def setUp(self):
        temporaire = tempfile.TemporaryDirectory()
        self.addCleanup(temporaire.cleanup)
        self.racine = Path(temporaire.name)
        self.d = fabriquer(self.racine, humeurs=("reflechit", "dort"))
        self.r = charger(self.d)

    def avec(self, **changes):
        humeur = replace(self.r.humeurs["reflechit"], **changes)
        return replace(self.r, humeurs={"reflechit": humeur})

    def source(self, n):
        return self.d / "sources" / "animations" / "essai" / f"{n:02d}.png"


class TestComposition(Personnage):
    def test_seize_images_au_cadre(self):
        images = composer(self.d, self.r, "reflechit")
        self.assertEqual(len(images), 16)
        self.assertEqual((images[0].largeur, images[0].hauteur), (96, 96))
        # À l'image 5 : un trait clair en x = 5, un trait sombre en x = 8 - 5.
        self.assertEqual(pixel(images[5], 5, 30), CLAIR)
        self.assertEqual(pixel(images[5], 3, 30), SOMBRE)

    def test_l_ordre_choisit_l_image_source(self):
        ordre = (3, 2, 1, 0) * 4
        images = composer(self.d, self.avec(ordre=ordre), "reflechit")
        self.assertEqual([pixel(i, 48, 48) for i in images], [SOURCES[n] for n in ordre])

    def test_accessoire_derriere_puis_devant(self):
        (a,) = self.r.humeurs["reflechit"].accessoires
        a = replace(a, images=("a-0",), positions=((47, 47),) * 16, devant=(False,) * 8 + (True,) * 8)
        images = composer(self.d, self.avec(accessoires=(a,), ordre=(0,) * 16), "reflechit")
        self.assertEqual([pixel(i, 47, 47) for i in images], [SOURCES[0]] * 8 + [ACCESSOIRES[0]] * 8)

    def test_cycle_d_accessoire(self):
        images = composer(self.d, self.r, "reflechit")
        attendu = [ACCESSOIRES[n] for n in [0] * 4 + [1] * 4 + [0] * 4 + [1] * 4]
        self.assertEqual([pixel(i, 2, 2) for i in images], attendu)

    def test_le_cadre_demande_recentre_la_scene(self):
        (a,) = self.r.humeurs["reflechit"].accessoires
        r = self.avec(accessoires=(replace(a, positions=((20, 20),) * 16),), ordre=(0,) * 16)
        grand = composer(self.d, r, "reflechit", cadre=96)[0]
        petit = composer(self.d, r, "reflechit", cadre=80)[0]
        self.assertEqual(petit.largeur, 80)
        for x, y, couleur in ((44, 44, SOURCES[0]), (51, 51, SOURCES[0]), (20, 20, ACCESSOIRES[0])):
            self.assertEqual(pixel(grand, x, y), couleur)
            self.assertEqual(pixel(petit, x - 8, y - 8), couleur)
        self.assertNotEqual(pixel(petit, 44, 44), SOURCES[0])

    def test_sprite_coupe_refuse(self):
        # Seule l'image 3 dépasse ; elle sort en troisième position. En cadre 80, (80, 12) devient (72, 4).
        ecrire_png(unie(10, 8, SOURCES[3]), self.source(3))
        r = self.avec(ordre=(0, 1, 3, 2) * 4, sprite=(80, 12))
        with self.assertRaisesRegex(ErreurMontage, "^reflechit : sprite coupé par le cadre, image 3$"):
            composer(self.d, r, "reflechit", cadre=80)

    def test_bord_transparent_hors_cadre_accepte(self):
        # En cadre 80, (4, 4) devient (-4, -4) : seuls des pixels transparents dépassent.
        ecrire_png(centree(88, 8, SOURCES[0]), self.source(0))
        r = self.avec(ordre=(0,) * 16, sprite=(4, 4))
        images = composer(self.d, r, "reflechit", cadre=80)
        self.assertEqual((images[0].largeur, pixel(images[0], 40, 40)), (80, SOURCES[0]))

    def test_humeur_non_definie_refusee(self):
        with self.assertRaisesRegex(ErreurMontage, "^humeur inconnue : pilote$"):
            composer(self.d, self.r, "pilote")


class TestGif(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temporaire = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporaire.cleanup)
        racine = Path(temporaire.name)
        dossier = fabriquer(racine, humeurs=("reflechit",))
        # Source 0 : moitié gauche transparente, moitié droite à demi opaque.
        r, v, b, _ = SOURCES[0]
        ligne = bytes((r, v, b, 0)) * 4 + bytes((r, v, b, 128)) * 4
        ecrire_png(Image(8, 8, ligne * 8), dossier / "sources" / "animations" / "essai" / "00.png")
        cls.images = composer(dossier, charger(dossier), "reflechit")
        cls.chemin = racine / "un.gif"
        ecrire_gif(cls.images, cls.chemin)
        cls.lues = lire_gif(cls.chemin)
        ecrire_gif(composer(dossier, charger(dossier), "reflechit"), racine / "deux.gif")
        cls.relues = lire_gif(racine / "deux.gif")

    def test_gif_fidele_au_pixel(self):
        self.assertEqual(len(self.lues), 16)
        self.assertEqual((self.lues[0].largeur, self.lues[0].hauteur), (768, 768))
        for x, y in ((0, 0), (2, 2), (5, 8), (48, 48), (95, 95)):
            for n in (0, 5, 15):
                self.assertEqual(
                    pixel(self.lues[n], 8 * x + 3, 8 * y + 3), pixel(self.images[n], x, y)
                )

    def test_gif_sans_transparence(self):
        for lue in self.lues:
            self.assertEqual(set(lue.rgba[3::4]), {255})
        # L'image 0 montre la source 0, posée en (44, 44) : ni trou ni liseré.
        fond = grille(96, 0)
        lue = self.lues[0]
        # Le point transparent (44, 48) est sur un trait clair de la grille.
        self.assertEqual(pixel(lue, 8 * 44 + 3, 8 * 48 + 3), CLAIR)
        melange = tuple(
            (s * 128 + f * 127 + 127) // 255 for s, f in zip(SOURCES[0][:3], pixel(fond, 51, 44))
        )
        self.assertEqual(pixel(lue, 8 * 51 + 3, 8 * 44 + 3), (*melange, 255))

    def test_meme_entree_meme_gif(self):
        self.assertEqual(self.lues, self.relues)

    def test_boucle_infinie(self):
        self.assertIn(b"NETSCAPE2.0\x03\x01\x00\x00\x00", self.chemin.read_bytes())

    def test_un_lien_en_destination_est_remplace_sans_toucher_sa_cible(self):
        with tempfile.TemporaryDirectory() as dehors:
            cible = Path(dehors) / "cible.txt"
            cible.write_bytes(b"intacte")
            lien = self.chemin.with_name("lien.gif")
            lien.symlink_to(cible)
            ecrire_gif(self.images, lien)
            self.assertEqual(cible.read_bytes(), b"intacte")
            self.assertFalse(lien.is_symlink())
            self.assertTrue(lien.read_bytes().startswith(b"GIF89a"))

    def test_echec_d_ecriture_garde_l_ancien_gif(self):
        def panne(commande, **options):
            Path(commande[-1].removeprefix("file:")).write_bytes(b"tronque")
            raise subprocess.CalledProcessError(1, commande, stderr=b"panne")

        with tempfile.TemporaryDirectory() as dossier:
            ancien = Path(dossier) / "ancien.gif"
            ancien.write_bytes(b"ancien")
            with (
                mock.patch.object(subprocess, "run", panne),
                self.assertRaises(subprocess.CalledProcessError),
            ):
                ecrire_gif(self.images, ancien)
            self.assertEqual(ancien.read_bytes(), b"ancien")
            self.assertEqual(list(Path(dossier).iterdir()), [ancien])

    def test_lire_gif_refuse_une_taille_hors_bornes_avant_ffmpeg(self):
        chemin = self.chemin.with_name("demesure.gif")
        for largeur, hauteur in ((0, 8), (8, 0), (1025, 8), (8, 1025)):
            with self.subTest((largeur, hauteur)):
                chemin.write_bytes(
                    b"GIF89a" + largeur.to_bytes(2, "little") + hauteur.to_bytes(2, "little")
                )
                with mock.patch.object(subprocess, "run") as ffmpeg:
                    with self.assertRaisesRegex(ValueError, "^taille refusée .*demesure.gif$"):
                        lire_gif(chemin)
                ffmpeg.assert_not_called()

    def test_lire_gif_refuse_une_signature_fausse(self):
        chemin = self.chemin.with_name("faux.gif")
        chemin.write_bytes(b"GIF90a" + (8).to_bytes(2, "little") * 2)
        with mock.patch.object(subprocess, "run") as ffmpeg:
            with self.assertRaisesRegex(ValueError, "^pas un GIF : .*faux.gif$"):
                lire_gif(chemin)
        ffmpeg.assert_not_called()

    def test_lire_gif_refuse_un_decodage_d_une_autre_taille(self):
        chemin = self.chemin.with_name("menteur.gif")
        chemin.write_bytes(b"GIF89a" + (2).to_bytes(2, "little") * 2)
        for octets in (15, 17):
            with self.subTest(octets):
                rendu = subprocess.CompletedProcess([], 0, stdout=bytes(octets))
                with mock.patch.object(subprocess, "run", return_value=rendu):
                    with self.assertRaisesRegex(
                        ValueError, "^image illisible en entier : .*menteur.gif$"
                    ):
                        lire_gif(chemin)

    def test_lire_gif_borne_le_nombre_d_images(self):
        # 70 images d'un pixel : en-tête, palette de deux couleurs, puis les blocs répétés.
        entete = b"GIF89a\x01\x00\x01\x00\x80\x00\x00" + b"\x00\x00\x00\xff\xff\xff"
        image = (b"\x21\xf9\x04\x00\x0c\x00\x00\x00" + b"\x2c\x00\x00\x00\x00\x01\x00\x01\x00\x00"
                 + b"\x02\x02\x44\x01\x00")
        chemin = self.chemin.with_name("long.gif")
        chemin.write_bytes(entete + image * 70 + b";")
        self.assertEqual(len(lire_gif(chemin)), 64)

    def test_lire_gif_garde_chaque_image_malgre_des_delais_inegaux(self):
        octets = bytearray(self.chemin.read_bytes())
        debut, anciens = 0, 0
        for _ in range(3):
            # Extension de contrôle graphique : le délai suit l'octet des drapeaux.
            debut = octets.index(b"\x21\xf9\x04", debut) + 4
            anciens += int.from_bytes(octets[debut : debut + 2], "little")
            octets[debut : debut + 2] = (50).to_bytes(2, "little")
        inegal = self.chemin.with_name("inegal.gif")
        inegal.write_bytes(octets)

        lues = lire_gif(inegal)
        self.assertEqual(len(lues), 16)
        # assertTrue : le diff de 16 images de 2 Mo ne finirait pas.
        self.assertTrue(lues == self.lues, "images changées")
        self.assertEqual(mesurer(inegal).duree_cs, mesurer(self.chemin).duree_cs - anciens + 150)


class TestMonter(Personnage):
    def refuse(self, *arguments) -> str:
        sortie = self.racine / "sortie"
        sortie.mkdir(exist_ok=True)
        r = monter(*arguments, "--sortie", sortie)
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        self.assertEqual(list(sortie.iterdir()), [])
        return r.stderr

    def test_reglages_faux_n_ecrit_rien(self):
        texte = texte_reglages(("reflechit", "dort")).replace("tenue = 4", "tenue = 0")
        (self.d / "reglages.toml").write_text(texte, encoding="utf-8")
        self.assertEqual(self.refuse(self.d), "reflechit : tenue doit être un entier d'au moins 1\n")

    def test_montage_faux_n_ecrit_rien(self):
        # La première humeur est juste, la seconde coupe le sprite.
        debut, fin = texte_reglages(("reflechit", "dort")).split("[humeurs.dort]")
        texte = debut + "[humeurs.dort]" + fin.replace("[44, 44]", "[92, 44]")
        (self.d / "reglages.toml").write_text(texte, encoding="utf-8")
        self.assertEqual(self.refuse(self.d), "dort : sprite coupé par le cadre, image 0\n")

    def test_fichier_de_reglages_illisible_ou_absent(self):
        (self.d / "reglages.toml").write_text("version =", encoding="utf-8")
        self.assertIn("at end of document", self.refuse(self.d))
        vide = self.racine / "vide"
        vide.mkdir()
        self.assertIn("reglages.toml", self.refuse(vide))

    def test_dossier_de_personnage_absent(self):
        absent = self.racine / "personne"
        self.assertEqual(self.refuse(absent), f"dossier de personnage introuvable : {absent}\n")

    def test_echec_de_ffmpeg_montre_son_message(self):
        entete = self.source(0).read_bytes()[:24]
        self.source(0).write_bytes(entete + b"abime")
        self.assertIn("Decoding error", self.refuse(self.d))

    def test_ffmpeg_trop_long_sans_trace(self):
        delai = subprocess.TimeoutExpired(["ffmpeg", "-v", "error"], 60)
        erreurs = io.StringIO()
        with (
            mock.patch.object(commande, "composer", side_effect=delai),
            mock.patch.object(sys, "argv", ["monter.py", str(self.d)]),
            contextlib.redirect_stderr(erreurs),
        ):
            self.assertEqual(commande.principal(), 1)
        self.assertEqual(erreurs.getvalue(), "ffmpeg : délai de 60 s dépassé\n")

    def test_toutes_les_humeurs_definies_dans_le_dossier_du_personnage(self):
        (self.d / "reglages.toml").write_text(texte_reglages(), encoding="utf-8")
        r = monter(self.d)
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "5 GIF conformes\n", ""))
        self.assertEqual(
            sorted(p.name for p in self.d.glob("*.gif")), sorted(f"{h}.gif" for h in HUMEURS)
        )

    def test_humeur_cadre_et_sortie_choisis(self):
        sortie = self.racine / "ailleurs" / "gifs"
        r = monter(self.d, "--humeur", "dort", "--cadre", "80", "--sortie", sortie)
        self.assertEqual((r.returncode, r.stderr), (0, ""))
        self.assertEqual([p.name for p in sortie.iterdir()], ["dort.gif"])
        self.assertEqual(lire_gif(sortie / "dort.gif")[0].largeur, 640)
        self.assertEqual(list(self.d.glob("*.gif")), [])
