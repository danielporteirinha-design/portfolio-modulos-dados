"""Fluxo de pessoas e fila no caixa a partir de CONTAGENS por minuto (nenhuma imagem e guardada).

A simulacao gera o dia de uma loja ficticia (chegadas com picos de manha, almoco e fim de tarde) e calcula,
minuto a minuto, quantas pessoas estao na loja e quantas estao na zona do caixa. O alerta de fila dispara
quando a zona do caixa passa de LIMITE_FILA pessoas por MINUTOS_ALERTA minutos seguidos.

A mesma serie de chegadas e usada com 1 e com 2 caixas, para a comparacao isolar o efeito do atendimento.
"""
from __future__ import annotations

import heapq

import numpy as np
import pandas as pd

INICIO, FIM = 6 * 60, 20 * 60
LIMITE_FILA = 3
MINUTOS_ALERTA = 3
PERFIL = {6: 0.15, 7: 0.55, 8: 0.65, 9: 0.35, 10: 0.2, 11: 0.3, 12: 0.55, 13: 0.45, 14: 0.2, 15: 0.2, 16: 0.3, 17: 0.6, 18: 0.65, 19: 0.3}  # chegadas por minuto (padaria de bairro: ate ~40 por hora no pico)


def gerar_chegadas(semente: int) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(semente)
    minutos = []
    for m in range(INICIO, FIM):
        minutos += [m + rng.random()] * int(rng.poisson(PERFIL[m // 60]))
    chegada = np.array(sorted(minutos))
    passeio = rng.lognormal(mean=np.log(4.5), sigma=0.5, size=len(chegada))   # minutos andando pela loja
    return chegada, passeio


def simular_dia(chegada: np.ndarray, passeio: np.ndarray, n_caixas: int, semente_atendimento: int, atendimento_medio: float = 1.4) -> tuple[pd.DataFrame, np.ndarray]:
    rng = np.random.default_rng(semente_atendimento)
    duracao = rng.exponential(atendimento_medio, len(chegada))
    na_fila: list[tuple[float, int]] = []   # (instante em que entrou na fila, cliente)
    livre_em = [0.0] * n_caixas
    esperas = np.zeros(len(chegada))
    termina_passeio = sorted(zip(chegada + passeio, range(len(chegada))))
    eventos = []   # (saida do cliente, cliente) para contar quem esta na loja
    i = 0
    linhas = []
    for m in range(INICIO, FIM):
        t = float(m)
        while i < len(termina_passeio) and termina_passeio[i][0] <= t + 1:
            heapq.heappush(na_fila, termina_passeio[i])
            i += 1
        for c in range(n_caixas):
            while na_fila and livre_em[c] <= t + 1 and na_fila[0][0] <= t + 1:
                entrou, cli = heapq.heappop(na_fila)
                inicio = max(livre_em[c], entrou)
                esperas[cli] = inicio - entrou
                livre_em[c] = inicio + duracao[cli]
                heapq.heappush(eventos, (livre_em[c], cli))
        ainda_na_fila = sum(1 for e, _ in na_fila if e <= t + 1)
        em_atendimento = sum(1 for x in livre_em if x > t + 1)
        na_loja = int((chegada <= t + 1).sum()) - sum(1 for s, _ in eventos if s <= t + 1)
        linhas.append({"minuto": m, "hora": m // 60, "pessoas_na_loja": max(na_loja, 0), "pessoas_no_caixa": ainda_na_fila + em_atendimento})
    df = pd.DataFrame(linhas)
    acima = (df["pessoas_no_caixa"] > LIMITE_FILA).astype(int)
    seguidos = acima.groupby((acima == 0).cumsum()).cumsum()
    df["alerta_fila"] = seguidos >= MINUTOS_ALERTA
    return df, esperas
