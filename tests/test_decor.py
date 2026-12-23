import unittest

from pixgif.decor import CLAIR, FOND, SOMBRE, grille
from pixgif.images import pixel


class TestGrille(unittest.TestCase):
    def test_la_boucle_est_sans_raccord(self):
        self.assertEqual(grille(96, 16), grille(96, 0))
        self.assertNotEqual(grille(96, 1), grille(96, 0))

    def test_trois_couleurs_seulement(self):
        g = grille(80, 5)
        self.assertEqual(
            {pixel(g, x, y) for x in range(80) for y in range(80)}, {FOND, CLAIR, SOMBRE}
        )

    def test_les_deux_grilles_vont_en_sens_inverse(self):
        self.assertEqual(pixel(grille(96, 0), 0, 3), CLAIR)  # trait clair en x = n
        self.assertEqual(pixel(grille(96, 2), 2, 3), CLAIR)
        self.assertEqual(pixel(grille(96, 0), 8, 3), SOMBRE)  # trait sombre en x = 8 - n
        self.assertEqual(pixel(grille(96, 2), 6, 3), SOMBRE)

    def test_le_clair_passe_devant_le_sombre(self):
        self.assertEqual(pixel(grille(96, 4), 4, 3), CLAIR)  # les deux traits en x = 4

    def test_cote_hors_pas_refuse(self):
        with self.assertRaises(ValueError):
            grille(88, 0)
