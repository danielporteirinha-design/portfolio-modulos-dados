"""Anonimizacao por padrao: so o quadro ja anonimizado sai do computador local.

Regras:
  * toda pessoa detectada e coberta por pixelizacao em blocos (mais dificil de reverter que desfoque gaussiano);
  * a caixa e ampliada por uma margem de seguranca, porque detectores erram a posicao em alguns pixels;
  * a funcao de verificacao compara o quadro anonimizado com o original: dentro das caixas o detalhe precisa
    cair e fora delas o quadro precisa ficar IDENTICO.

Limite que nenhuma margem resolve: pessoa NAO detectada (falso negativo) aparece inteira. Por isso a retencao
de imagens deve ser curta e o acesso restrito, independentemente da anonimizacao.
"""
from __future__ import annotations

import numpy as np
from PIL import Image

BLOCO = 18


def ampliar(caixa: tuple[int, int, int, int], margem: float, largura: int, altura: int) -> tuple[int, int, int, int]:
    x0, y0, x1, y1 = caixa
    dx, dy = (x1 - x0) * margem, (y1 - y0) * margem
    return (max(0, int(x0 - dx)), max(0, int(y0 - dy)), min(largura, int(x1 + dx)), min(altura, int(y1 + dy)))


def _pixelizar(regiao: Image.Image, bloco: int) -> Image.Image:
    """Grade exata bloco x bloco ancorada no canto da regiao; cada bloco recebe a cor media (blocos das bordas podem ser menores)."""
    a = np.asarray(regiao.convert("RGB"), dtype=np.float64)
    h, w, _ = a.shape
    saida = np.empty_like(a)
    for y in range(0, h, bloco):
        for x in range(0, w, bloco):
            saida[y:y + bloco, x:x + bloco] = a[y:y + bloco, x:x + bloco].mean(axis=(0, 1))
    return Image.fromarray(saida.round().astype(np.uint8))


def anonimizar(img: Image.Image, caixas: list[tuple[int, int, int, int]], margem: float = 0.15, bloco: int = BLOCO) -> Image.Image:
    saida = img.copy()
    for c in caixas:
        x0, y0, x1, y1 = ampliar(c, margem, img.width, img.height)
        if x1 <= x0 or y1 <= y0:
            continue
        saida.paste(_pixelizar(saida.crop((x0, y0, x1, y1)), bloco), (x0, y0))
    return saida


def _detalhe_fino(img: Image.Image, regiao: tuple[int, int, int, int], bloco: int) -> float:
    """Variancia media DENTRO de blocos bloco x bloco (detalhe menor que o bloco).

    Nao usa laplaciano: a pixelizacao cria bordas nitidas ENTRE blocos, que o laplaciano contaria como detalhe.
    Depois de pixelizar, cada bloco e quase uniforme e esta medida cai perto de zero. O formato grosseiro
    da silhueta (na escala do bloco) continua visivel: esta medida NAO afirma que a forma some.
    """
    cinza = np.asarray(img.crop(regiao).convert("L"), dtype=np.float64)
    h, w = (cinza.shape[0] // bloco) * bloco, (cinza.shape[1] // bloco) * bloco
    if h == 0 or w == 0:
        return 0.0
    blocos = cinza[:h, :w].reshape(h // bloco, bloco, w // bloco, bloco)
    return float(blocos.var(axis=(1, 3)).mean())


def verificar(original: Image.Image, anonimizada: Image.Image, caixas: list[tuple[int, int, int, int]], margem: float = 0.15, bloco: int = BLOCO) -> dict:
    """Mede se a anonimizacao fez o que prometeu (usado nos testes e no relatorio)."""
    o, a = np.asarray(original, dtype=np.int16), np.asarray(anonimizada, dtype=np.int16)
    dentro = np.zeros(o.shape[:2], bool)
    razoes = []
    for c in caixas:
        x0, y0, x1, y1 = ampliar(c, margem, original.width, original.height)
        dentro[y0:y1, x0:x1] = True
        antes = _detalhe_fino(original, (x0, y0, x1, y1), bloco)
        if antes > 0:
            razoes.append(_detalhe_fino(anonimizada, (x0, y0, x1, y1), bloco) / antes)
    fora_identico = bool(np.array_equal(o[~dentro], a[~dentro])) if (~dentro).any() else True
    return {"detalhe_fino_restante_nas_caixas": float(np.median(razoes)) if razoes else 0.0, "fora_das_caixas_identico": fora_identico}


def cobertura_de_pixels(gabarito: list[dict], caixas: list[tuple[int, int, int, int]], margem: float, largura: int, altura: int) -> float:
    """Fracao dos pixels de pessoa (gabarito) que ficam dentro de alguma caixa anonimizada."""
    pessoa = np.zeros((altura, largura), bool)
    for g in gabarito:
        pessoa |= g["mascara"]
    if not pessoa.any():
        return 1.0
    coberto = np.zeros_like(pessoa)
    for c in caixas:
        x0, y0, x1, y1 = ampliar(c, margem, largura, altura)
        coberto[y0:y1, x0:x1] = True
    return float((pessoa & coberto).sum() / pessoa.sum())
