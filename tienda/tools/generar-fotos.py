"""Fotos de prueba (recuadros de color con un dibujo simple) para la API simulada. No son productos reales."""
import pathlib
from PIL import Image, ImageDraw

DESTINO = pathlib.Path(__file__).parent / "fotos"
COLORES = [
    ("#f4e3d7", "#b5651d"), ("#dfe9f3", "#2f5d8a"), ("#e3f1e3", "#2e7d32"), ("#f6e7f0", "#8e3b67"),
    ("#fff3cd", "#a07800"), ("#e8e8e8", "#424242"), ("#e0f4f4", "#00796b"), ("#fde0dc", "#c62828"),
    ("#ede7f6", "#5e35b1"), ("#f1f8e9", "#558b2f"), ("#fff8e1", "#ef6c00"), ("#e3f2fd", "#1565c0"),
]

for i, (fondo, tinta) in enumerate(COLORES, start=1):
    for variante in range(1, 4):
        img = Image.new("RGB", (1200, 1200), fondo)
        d = ImageDraw.Draw(img)
        if variante == 1:
            d.ellipse((300, 300, 900, 900), fill=tinta)
            d.ellipse((450, 450, 750, 750), fill=fondo)
        elif variante == 2:
            d.rounded_rectangle((320, 260, 880, 940), radius=80, fill=tinta)
        else:
            d.polygon([(600, 250), (950, 900), (250, 900)], fill=tinta)
        img.save(DESTINO / f"p{i}-{variante}.jpg", quality=82)
print("listo")
