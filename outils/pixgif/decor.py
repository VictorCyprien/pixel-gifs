"""Le décor de combat : deux grilles violettes qui défilent en sens inverse."""

from pixgif.images import Image

PAS = 16
FOND = (0, 0, 0, 255)
CLAIR = (0x6A, 0x1F, 0x8F, 255)
SOMBRE = (0x2C, 0x0D, 0x3D, 255)


def grille(cote: int, n: int) -> Image:
    """L'image n du décor, carrée ; la boucle se referme tous les PAS."""
    if cote % PAS:
        raise ValueError(f"le côté {cote} n'est pas un multiple de {PAS}")

    def couleur(x: int, y: int) -> tuple[int, int, int, int]:
        if (x - n) % PAS == 0 or (y - n) % PAS == 0:
            return CLAIR
        if (x + n - PAS // 2) % PAS == 0 or (y + n - PAS // 2) % PAS == 0:
            return SOMBRE
        return FOND

    return Image(cote, cote, b"".join(bytes(couleur(x, y)) for y in range(cote) for x in range(cote)))
