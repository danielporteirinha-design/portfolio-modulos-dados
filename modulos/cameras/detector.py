"""Contrato do detector de pessoas e um detector SIMULADO para a demonstracao.

O modulo de producao usa um modelo de deteccao de objetos pronto (sem treino) rodando no computador local.
Aqui o detector e SIMULADO a partir do gabarito, com erro de posicao e falsos negativos configuraveis,
porque o objetivo e medir como a anonimizacao se comporta DADO um detector imperfeito, e nao medir um modelo.

Nao existe reconhecimento facial neste repositorio: nenhuma funcao identifica quem e a pessoa.
"""
from __future__ import annotations

from typing import Protocol

import numpy as np


class DetectorDePessoas(Protocol):
    def detectar(self, cena: dict) -> list[tuple[int, int, int, int]]:
        """Devolve caixas (x0, y0, x1, y1) de pessoas na cena."""


class DetectorSimulado:
    def __init__(self, recall: float, erro_posicao: float, rng: np.random.Generator, falsos_positivos: float = 0.05):
        self.recall, self.erro, self.rng, self.fp = recall, erro_posicao, rng, falsos_positivos

    def detectar(self, cena: dict) -> list[tuple[int, int, int, int]]:
        caixas = []
        for g in cena["gabarito"]:
            if self.rng.random() > self.recall:
                continue  # falso negativo: pessoa nao detectada
            x0, y0, x1, y1 = g["caixa"]
            w, h = x1 - x0, y1 - y0
            dx, dy = self.rng.normal(0, self.erro * w), self.rng.normal(0, self.erro * h)
            sw, sh = 1 + self.rng.normal(0, self.erro), 1 + self.rng.normal(0, self.erro)
            cx, cy = (x0 + x1) / 2 + dx, (y0 + y1) / 2 + dy
            caixas.append((int(cx - w * sw / 2), int(cy - h * sh / 2), int(cx + w * sw / 2), int(cy + h * sh / 2)))
        if self.rng.random() < self.fp:
            x = int(self.rng.integers(0, 500))
            caixas.append((x, 100, x + 80, 220))
        return caixas
