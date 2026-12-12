"""Tratamento de foto de produto para o cadastro: filtro de qualidade, remocao de fundo e padronizacao.

Passos (todos locais, sem enviar a imagem a nenhum servico):
  1. filtro de qualidade: resolucao minima, nitidez (variancia do laplaciano) e brilho medio;
  2. remocao de fundo: o fundo e ajustado por um plano (a + b*x + c*y por canal) nas bordas da foto,
     a diferenca para o plano separa o produto, sombras (mesma cor, mais escuras) sao descartadas e
     fica o maior componente conexo;
  3. padronizacao: recorte com margem, quadrado 800x800 com fundo branco (e PNG com transparencia).

O resultado e uma PROPOSTA: o operador ve o antes/depois e confirma. Foto reprovada nao e descartada
em silencio: volta com o motivo ("desfocada", "escura", "resolucao baixa").
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

LADO_MIN = 400
NITIDEZ_MIN = 10.0  # calibrado em lote separado (ver calibrar_nitidez); o palpite inicial de 60 reprovava fotos boas
BRILHO_MIN, BRILHO_MAX = 60.0, 225.0
SAIDA = 800


@dataclass(frozen=True)
class Qualidade:
    aprovada: bool
    motivo: str | None
    nitidez: float
    brilho: float
    lado_menor: int


def _laplaciano_var(cinza: np.ndarray) -> float:
    k = cinza[1:-1, 1:-1] * -4 + cinza[:-2, 1:-1] + cinza[2:, 1:-1] + cinza[1:-1, :-2] + cinza[1:-1, 2:]
    return float(k.var())


def avaliar_qualidade(img: Image.Image, nitidez_min: float = NITIDEZ_MIN) -> Qualidade:
    # a nitidez e medida numa versao de 400 px de lado menor, para nao depender da resolucao original
    pequena = img.convert("L")
    f = 400 / min(pequena.size)
    if f < 1:
        pequena = pequena.resize((int(pequena.width * f), int(pequena.height * f)), Image.LANCZOS)
    cinza = np.asarray(pequena, dtype=np.float64)
    nitidez, brilho, lado = _laplaciano_var(cinza), float(cinza.mean()), min(img.size)
    if lado < LADO_MIN:
        return Qualidade(False, "resolucao_baixa", nitidez, brilho, lado)
    if brilho < BRILHO_MIN or brilho > BRILHO_MAX:
        return Qualidade(False, "iluminacao", nitidez, brilho, lado)
    if nitidez < nitidez_min:
        return Qualidade(False, "desfocada", nitidez, brilho, lado)
    return Qualidade(True, None, nitidez, brilho, lado)


def _plano_de_fundo(arr: np.ndarray, faixa: int = 12) -> np.ndarray:
    h, w, _ = arr.shape
    yy, xx = np.mgrid[0:h, 0:w]
    borda = np.zeros((h, w), bool)
    borda[:faixa], borda[-faixa:], borda[:, :faixa], borda[:, -faixa:] = True, True, True, True
    A = np.stack([np.ones(borda.sum()), xx[borda] / w, yy[borda] / h], axis=1)
    A_todos = np.stack([np.ones(h * w), xx.ravel() / w, yy.ravel() / h], axis=1)
    plano = np.zeros_like(arr, dtype=np.float64)
    for c in range(3):
        coef, *_ = np.linalg.lstsq(A, arr[..., c][borda], rcond=None)
        plano[..., c] = (A_todos @ coef).reshape(h, w)
    return plano


def segmentar(img: Image.Image) -> np.ndarray:
    """Devolve a mascara booleana do produto."""
    arr = np.asarray(img.convert("RGB"), dtype=np.float64)
    plano = _plano_de_fundo(arr)
    dif = np.sqrt(((arr - plano) ** 2).sum(axis=2))
    razao = arr / np.clip(plano, 1, None)
    sombra = (razao.max(axis=2) - razao.min(axis=2) < 0.14) & (razao.mean(axis=2) < 0.97) & (razao.mean(axis=2) > 0.35)
    mascara = (dif > 38) & ~sombra
    m = Image.fromarray((mascara * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(5))
    mascara = np.asarray(m) > 127
    mascara = ndimage.binary_closing(mascara, iterations=3)
    mascara = ndimage.binary_fill_holes(mascara)
    rotulos, n = ndimage.label(mascara)
    if n == 0:
        return mascara
    tamanhos = ndimage.sum(mascara, rotulos, range(1, n + 1))
    return rotulos == (1 + int(np.argmax(tamanhos)))


def padronizar(img: Image.Image, mascara: np.ndarray) -> tuple[Image.Image, Image.Image]:
    """Recorta, centraliza e devolve (jpg branco 800x800, png transparente 800x800)."""
    ys, xs = np.where(mascara)
    if len(ys) == 0:
        raise ValueError("Nenhum produto encontrado na foto.")
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    rgba = np.dstack([np.asarray(img.convert("RGB")), (mascara * 255).astype(np.uint8)])
    recorte = Image.fromarray(rgba[y0:y1, x0:x1], "RGBA")
    alvo = int(SAIDA * 0.84)
    f = alvo / max(recorte.size)
    recorte = recorte.resize((max(1, int(recorte.width * f)), max(1, int(recorte.height * f))), Image.LANCZOS)
    png = Image.new("RGBA", (SAIDA, SAIDA), (0, 0, 0, 0))
    pos = ((SAIDA - recorte.width) // 2, (SAIDA - recorte.height) // 2)
    png.paste(recorte, pos, recorte)
    jpg = Image.new("RGB", (SAIDA, SAIDA), (255, 255, 255))
    jpg.paste(recorte, pos, recorte)
    return jpg, png


def iou(mascara: np.ndarray, gabarito: np.ndarray) -> float:
    uniao = np.logical_or(mascara, gabarito).sum()
    return float(np.logical_and(mascara, gabarito).sum() / uniao) if uniao else 0.0


def calibrar_nitidez(nitidez_nitidas: list[float], nitidez_desfocadas: list[float]) -> float:
    """Limiar no ponto medio geometrico entre a pior foto nitida e a melhor foto desfocada de um lote de CALIBRACAO.

    Exige que as duas faixas nao se sobreponham; se se sobrepuserem, falha com mensagem clara em vez de chutar.
    """
    pior_nitida, melhor_desfocada = min(nitidez_nitidas), max(nitidez_desfocadas)
    if melhor_desfocada >= pior_nitida:
        raise ValueError(f"Faixas se sobrepoem (nitida minima {pior_nitida:.1f} <= desfocada maxima {melhor_desfocada:.1f}): o laplaciano nao separa este lote.")
    return float((pior_nitida * max(melhor_desfocada, 0.5)) ** 0.5)
