"""Cenas SINTETICAS de loja (vista frontal simplificada) com silhuetas abstratas no lugar de pessoas.

Nenhuma imagem de pessoa real e usada ou gerada: as "pessoas" sao elipses coloridas. A cena devolve a
mascara exata de cada silhueta, usada como gabarito para medir a anonimizacao.
"""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

LARGURA, ALTURA = 640, 400


def _cenario(rng: np.random.Generator) -> Image.Image:
    y = np.linspace(0, 1, ALTURA)[:, None, None]
    parede = np.array([228, 220, 205]) * (1 - y) + np.array([196, 184, 166]) * y
    img = np.broadcast_to(parede, (ALTURA, LARGURA, 3)).copy() + rng.normal(0, 2.5, (ALTURA, LARGURA, 3))
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 250, LARGURA, ALTURA), fill=(176, 160, 138))             # piso
    for x in range(30, LARGURA, 140):                                        # prateleiras ao fundo
        d.rectangle((x, 60, x + 100, 200), fill=(150, 120, 90))
        for k in range(4):
            d.rectangle((x + 6, 70 + k * 32, x + 94, 92 + k * 32), fill=tuple(int(v) for v in rng.integers(120, 220, 3)))
    d.rectangle((430, 230, 620, 300), fill=(110, 82, 58))                   # balcao do caixa
    d.rectangle((440, 205, 500, 232), fill=(60, 70, 80))                    # equipamento do caixa
    return im


def gerar_cena(rng: np.random.Generator, n_pessoas: int) -> dict:
    cena = _cenario(rng)
    gabarito = []   # lista de (mascara L, caixa x0,y0,x1,y1)
    for _ in range(n_pessoas):
        h = int(rng.integers(150, 230))
        w = int(h * rng.uniform(0.34, 0.46))
        x = int(rng.integers(10, LARGURA - w - 10))
        y = int(np.clip(rng.integers(150, 300) - h // 2 + 60, 20, ALTURA - h - 5))
        cor = tuple(int(v) for v in rng.integers(30, 220, 3))
        camada = Image.new("RGBA", (LARGURA, ALTURA), (0, 0, 0, 0))
        d = ImageDraw.Draw(camada)
        d.ellipse((x + w * 0.25, y, x + w * 0.75, y + h * 0.2), fill=(*cor, 255))               # cabeca
        d.rounded_rectangle((x, y + h * 0.18, x + w, y + h * 0.62), int(w * 0.3), fill=(*cor, 255))  # tronco
        d.rounded_rectangle((x + w * 0.1, y + h * 0.6, x + w * 0.9, y + h), int(w * 0.2), fill=(*tuple(int(c * 0.6) for c in cor), 255))  # pernas
        cena.paste(camada.convert("RGB"), (0, 0), camada.split()[3])
        mascara = camada.split()[3].point(lambda v: 255 if v > 127 else 0)
        ys, xs = np.where(np.asarray(mascara) > 0)
        gabarito.append({"mascara": np.asarray(mascara) > 0, "caixa": (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)})
    return {"imagem": cena.filter(ImageFilter.GaussianBlur(0.6)), "gabarito": gabarito}
