"""Gera fotos SINTETICAS de produtos (garrafa, lata, caixa, sache) sobre fundos variados, com gabarito exato.

Cada foto sai com a mascara verdadeira do produto (para medir o recorte) e com um rotulo de defeito
conhecido (para medir o filtro de qualidade): ok, desfocada, escura ou baixa_resolucao.
Nenhuma foto real e usada. Produtos e marcas sao ficticios e nao ha texto nas embalagens.
"""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

TAMANHO = 640
FORMAS = ("garrafa", "lata", "caixa", "sache")
DEFEITOS = ("ok", "desfocada", "escura", "baixa_resolucao")


def _corpo(forma: str, cor: tuple, cor_rotulo: tuple, branco: bool) -> tuple[Image.Image, Image.Image]:
    """Desenha o produto numa camada RGBA propria (400x500) e devolve (imagem RGB, mascara L)."""
    w, h = 400, 500
    camada = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(camada)
    corpo = (245, 245, 242) if branco else cor
    if forma == "garrafa":
        d.rounded_rectangle((110, 130, 290, 480), 36, fill=corpo)
        d.rounded_rectangle((165, 40, 235, 150), 18, fill=corpo)
        d.rounded_rectangle((160, 20, 240, 62), 8, fill=cor_rotulo)
        d.rectangle((110, 250, 290, 360), fill=cor_rotulo)
    elif forma == "lata":
        d.rounded_rectangle((120, 60, 280, 470), 14, fill=corpo)
        d.ellipse((120, 45, 280, 85), fill=(190, 195, 200))
        d.rectangle((120, 200, 280, 330), fill=cor_rotulo)
    elif forma == "caixa":
        d.rectangle((70, 100, 330, 470), fill=corpo)
        d.polygon([(70, 100), (110, 60), (370, 60), (330, 100)], fill=tuple(int(c * 0.8) for c in corpo))
        d.polygon([(330, 100), (370, 60), (370, 430), (330, 470)], fill=tuple(int(c * 0.65) for c in corpo))
        d.rectangle((100, 190, 300, 360), fill=cor_rotulo)
    else:  # sache
        d.polygon([(90, 80), (310, 80), (330, 470), (70, 470)], fill=corpo)
        for x in range(90, 311, 14):
            d.line([(x, 60), (x + 4, 100)], fill=tuple(int(c * 0.7) for c in corpo), width=4)
        d.ellipse((140, 230, 260, 350), fill=cor_rotulo)
    rgb = camada.convert("RGB")
    mascara = camada.split()[3]
    return rgb, mascara


def _fundo(rng: np.random.Generator, tamanho: int) -> Image.Image:
    base = rng.integers(70, 210, 3)
    gx, gy = rng.uniform(-60, 60, 2)
    x = np.linspace(-0.5, 0.5, tamanho)[None, :, None]
    y = np.linspace(-0.5, 0.5, tamanho)[:, None, None]
    img = base[None, None, :] + gx * x + gy * y + rng.normal(0, 4, (tamanho, tamanho, 3))
    if rng.random() < 0.5:  # tampo com veios
        for k in range(8):
            yy = int(rng.integers(0, tamanho))
            img[yy:yy + 3] -= rng.integers(8, 22)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def gerar_foto(rng: np.random.Generator, forma: str, defeito: str) -> dict:
    cor = tuple(int(v) for v in rng.integers(40, 235, 3))
    cor_rotulo = tuple(int(v) for v in rng.integers(40, 235, 3))
    branco = bool(rng.random() < 0.12)  # embalagem branca: caso dificil de proposito
    prod, masc = _corpo(forma, cor, cor_rotulo, branco)
    escala = rng.uniform(0.62, 0.95)
    novo = (int(prod.width * escala), int(prod.height * escala))
    prod, masc = prod.resize(novo, Image.LANCZOS), masc.resize(novo, Image.LANCZOS)
    angulo = float(rng.uniform(-10, 10))
    prod = prod.rotate(angulo, expand=True, resample=Image.BICUBIC)
    masc = masc.rotate(angulo, expand=True, resample=Image.BICUBIC)

    fundo = _fundo(rng, TAMANHO)
    px = int(rng.integers(20, TAMANHO - prod.width - 20))
    py = int(rng.integers(10, TAMANHO - prod.height - 10))
    gabarito = Image.new("L", (TAMANHO, TAMANHO), 0)
    gabarito.paste(masc, (px, py))

    sombra = Image.new("L", (TAMANHO, TAMANHO), 0)
    ImageDraw.Draw(sombra).ellipse((px - 10, py + prod.height - 25, px + prod.width + 40, py + prod.height + 25), fill=110)
    sombra = sombra.filter(ImageFilter.GaussianBlur(14))
    escuro = Image.new("RGB", (TAMANHO, TAMANHO), (0, 0, 0))
    fundo = Image.composite(escuro, fundo, sombra.point(lambda v: int(v * 0.55)))
    fundo.paste(prod, (px, py), masc)
    foto = fundo

    if defeito == "desfocada":
        foto = foto.filter(ImageFilter.GaussianBlur(float(rng.uniform(5, 9))))
    elif defeito == "escura":
        foto = ImageEnhance.Brightness(foto).enhance(float(rng.uniform(0.22, 0.38)))
    elif defeito == "baixa_resolucao":
        foto = foto.resize((260, 260), Image.BILINEAR)
        gabarito = gabarito.resize((260, 260), Image.NEAREST)
    return {"foto": foto, "gabarito": gabarito, "forma": forma, "defeito": defeito, "branca": branco}


def gerar_lote(semente: int, n: int) -> list[dict]:
    rng = np.random.default_rng(semente)
    # 60% boas, 40% com defeito (distribuicao fixa para a medicao ser comparavel)
    pesos = np.array([0.6, 0.15, 0.13, 0.12])
    return [gerar_foto(rng, FORMAS[i % len(FORMAS)], str(rng.choice(DEFEITOS, p=pesos))) for i in range(n)]
