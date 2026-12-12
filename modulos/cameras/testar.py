"""Testes do modulo de cameras. Uso: python -m pytest modulos/cameras -q"""
import numpy as np

from cena_sintetica import ALTURA, LARGURA, gerar_cena
from detector import DetectorSimulado
from fluxo import gerar_chegadas, simular_dia
from privacidade import anonimizar, cobertura_de_pixels, verificar
from verificacao import decidir, interpretar_resposta


def _cena(n=3, semente=5):
    return gerar_cena(np.random.default_rng(semente), n)


def test_anonimizacao_remove_detalhe_dentro_e_preserva_fora():
    c = _cena()
    caixas = [g["caixa"] for g in c["gabarito"]]
    r = verificar(c["imagem"], anonimizar(c["imagem"], caixas), caixas)
    assert r["fora_das_caixas_identico"] and r["detalhe_fino_restante_nas_caixas"] < 0.10


def test_sem_pessoas_o_quadro_nao_muda():
    c = _cena(0)
    assert np.array_equal(np.asarray(anonimizar(c["imagem"], [])), np.asarray(c["imagem"]))


def test_margem_maior_cobre_mais_pixels():
    c = _cena(4, 9)
    deslocadas = [(x0 + 10, y0 + 12, x1 + 10, y1 + 12) for x0, y0, x1, y1 in (g["caixa"] for g in c["gabarito"])]
    c0 = cobertura_de_pixels(c["gabarito"], deslocadas, 0.0, LARGURA, ALTURA)
    c2 = cobertura_de_pixels(c["gabarito"], deslocadas, 0.2, LARGURA, ALTURA)
    assert c2 > c0


def test_detector_sem_erro_e_recall_total_acha_todas():
    c = _cena(3)
    caixas = DetectorSimulado(1.0, 0.0, np.random.default_rng(1), falsos_positivos=0.0).detectar(c)
    assert sorted(caixas) == sorted(g["caixa"] for g in c["gabarito"])


def test_duvida_vira_nao_deu_para_ver():
    assert decidir("nao_feito", 0.55).estado == "nao_deu_para_ver"
    assert decidir("feito", 0.9).estado == "feito"


def test_respostas_invalidas_nao_quebram():
    for ruim in ("", "{}", "nao e json", '{"estado": "talvez", "confianca": 0.9}', '{"estado": "feito", "confianca": 7}', '{"estado": "feito"}'):
        assert interpretar_resposta(ruim).estado == "nao_deu_para_ver"


def test_nao_feito_sempre_exige_revisao_humana():
    assert decidir("nao_feito", 0.95).exige_revisao_humana


def test_segundo_caixa_nao_piora_a_fila():
    ch, pas = gerar_chegadas(3)
    d1, e1 = simular_dia(ch, pas, 1, 8)
    d2, e2 = simular_dia(ch, pas, 2, 8)
    assert d2["alerta_fila"].sum() <= d1["alerta_fila"].sum() and e2.mean() <= e1.mean()
