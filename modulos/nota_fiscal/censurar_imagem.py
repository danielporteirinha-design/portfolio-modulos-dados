"""Ferramenta para tarjar (censurar) capturas de tela reais ANTES de publicar.

Pinta retangulos OPACOS sobre as regioes indicadas (desfoque e reversivel/legivel; tarja nao) e
regrava a imagem sem metadados (EXIF). Nao detecta dados sozinha: voce informa as regioes.

Uso:  python censurar_imagem.py entrada.png saida.png x1,y1,x2,y2 [x1,y1,x2,y2 ...]
Depois, confira a saida a olho antes de publicar: a ferramenta nao garante que nada ficou visivel.
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw

COR_TARJA = (17, 17, 17)


def tarjar(entrada: Path, saida: Path, regioes: list[tuple[int, int, int, int]]) -> Path:
    if not regioes:
        raise ValueError("Informe ao menos uma regiao x1,y1,x2,y2 (use a lista vazia so se nao ha dado sensivel).")
    img = Image.open(entrada).convert("RGB")
    larg, alt = img.size
    desenho = ImageDraw.Draw(img)
    for x1, y1, x2, y2 in regioes:
        if not (0 <= x1 < x2 <= larg and 0 <= y1 < y2 <= alt):
            raise ValueError(f"Regiao fora da imagem ({larg}x{alt}): {(x1, y1, x2, y2)}")
        desenho.rectangle([x1, y1, x2 - 1, y2 - 1], fill=COR_TARJA)
    limpa = Image.frombytes("RGB", img.size, img.tobytes())  # recria sem EXIF/metadados
    saida.parent.mkdir(parents=True, exist_ok=True)
    limpa.save(saida, format="PNG")
    return saida


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    try:
        regs = [tuple(int(v) for v in a.split(",")) for a in sys.argv[3:]]
        print(tarjar(Path(sys.argv[1]), Path(sys.argv[2]), regs))
    except (ValueError, OSError) as erro:
        sys.exit(f"Erro: {erro}")
