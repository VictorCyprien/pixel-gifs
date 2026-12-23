import tempfile
import unittest
from pathlib import Path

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

    def test_lire_png_d_un_fichier_absent_leve(self):
        with tempfile.TemporaryDirectory() as dossier:
            with self.assertRaises(FileNotFoundError):
                lire_png(Path(dossier) / "absent.png")
