import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from pixgif.images import Image, ecrire_png, lire_png, opaque_hors, pixel, poser, unie


class TestImages(unittest.TestCase):
    def test_poser_melange_un_pixel_semi_transparent(self):
        r = poser(unie(1, 1, (0, 0, 0, 255)), unie(1, 1, (255, 255, 255, 128)), 0, 0)
        self.assertEqual(pixel(r, 0, 0), (128, 128, 128, 255))

    def test_poser_ignore_ce_qui_depasse(self):
        r = poser(unie(2, 2, (0, 0, 0, 255)), unie(2, 2, (9, 9, 9, 255)), 1, 1)
        self.assertEqual(pixel(r, 1, 1), (9, 9, 9, 255))
        self.assertEqual(pixel(r, 0, 0), (0, 0, 0, 255))

    def test_opaque_hors(self):
        self.assertTrue(opaque_hors(unie(4, 4, (1, 1, 1, 255)), -1, 0, 4, 4))
        self.assertFalse(opaque_hors(unie(4, 4, (1, 1, 1, 0)), -1, 0, 4, 4))

    def test_aller_retour_png(self):
        # 3 × 2 pixels tous distincts, alpha compris.
        image = Image(3, 2, bytes(range(10, 250, 10)))
        with tempfile.TemporaryDirectory() as dossier:
            chemin = Path(dossier) / "image.png"
            ecrire_png(image, chemin)
            self.assertEqual(lire_png(chemin), image)

    def test_lire_png_refuse_une_taille_hors_bornes_avant_ffmpeg(self):
        with tempfile.TemporaryDirectory() as dossier:
            chemin = Path(dossier) / "demesure.png"
            for largeur, hauteur in ((0, 8), (8, 0), (1025, 8), (8, 1025)):
                with self.subTest((largeur, hauteur)):
                    # La signature et le début de IHDR suffisent : la taille y est.
                    chemin.write_bytes(
                        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
                        + largeur.to_bytes(4) + hauteur.to_bytes(4)
                    )
                    with mock.patch.object(subprocess, "run") as ffmpeg:
                        with self.assertRaisesRegex(ValueError, "^taille refusée .*demesure.png$"):
                            lire_png(chemin)
                    ffmpeg.assert_not_called()

    def test_lire_png_exige_ihdr_en_premier_bloc(self):
        # Les octets 16 à 24 annoncent 8 × 8, mais ce ne sont pas ceux d'un IHDR bien formé.
        with tempfile.TemporaryDirectory() as dossier:
            chemin = Path(dossier) / "deguise.png"
            for bloc in (b"\x00\x00\x00\rtEXt", b"\x00\x00\x00\x08IHDR"):
                with self.subTest(bloc):
                    chemin.write_bytes(
                        b"\x89PNG\r\n\x1a\n" + bloc + (8).to_bytes(4) + (8).to_bytes(4)
                    )
                    with mock.patch.object(subprocess, "run") as ffmpeg:
                        with self.assertRaisesRegex(ValueError, "^pas un PNG : .*deguise.png$"):
                            lire_png(chemin)
                    ffmpeg.assert_not_called()

    def test_lire_png_refuse_un_decodage_d_une_autre_taille(self):
        with tempfile.TemporaryDirectory() as dossier:
            chemin = Path(dossier) / "menteur.png"
            chemin.write_bytes(
                b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + (2).to_bytes(4) + (2).to_bytes(4)
            )
            for octets in (0, 15, 17, 64):
                with self.subTest(octets):
                    rendu = subprocess.CompletedProcess([], 0, stdout=bytes(octets))
                    with mock.patch.object(subprocess, "run", return_value=rendu):
                        with self.assertRaisesRegex(
                            ValueError, "^image illisible en entier : .*menteur.png$"
                        ):
                            lire_png(chemin)

    def test_lire_png_accepte_un_cote_de_1024(self):
        with tempfile.TemporaryDirectory() as dossier:
            chemin = Path(dossier) / "large.png"
            image = unie(1024, 1, (1, 2, 3, 255))
            ecrire_png(image, chemin)
            self.assertEqual(lire_png(chemin), image)

    def test_lire_png_d_un_fichier_absent_leve(self):
        with tempfile.TemporaryDirectory() as dossier:
            with self.assertRaises(FileNotFoundError):
                lire_png(Path(dossier) / "absent.png")
