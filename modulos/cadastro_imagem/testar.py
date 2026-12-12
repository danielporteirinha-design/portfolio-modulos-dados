"""Testes do tratamento de imagem. Uso: python -m pytest modulos/cadastro_imagem -q"""
import numpy as np
import pytest
from PIL import Image

from fotos_sinteticas import gerar_foto
from tratamento_imagem import SAIDA, avaliar_qualidade, iou, padronizar, segmentar


def _foto(defeito, semente=1, forma="caixa"):
    return gerar_foto(np.random.default_rng(semente), forma, defeito)


def test_foto_boa_passa_no_filtro():
    assert avaliar_qualidade(_foto("ok")["foto"]).aprovada


@pytest.mark.parametrize("defeito,motivo", [("desfocada", "desfocada"), ("escura", "iluminacao"), ("baixa_resolucao", "resolucao_baixa")])
def test_defeitos_sao_reprovados_com_motivo(defeito, motivo):
    q = avaliar_qualidade(_foto(defeito)["foto"])
    assert not q.aprovada and q.motivo == motivo


def test_saida_e_quadrada_800_com_fundo_branco():
    f = _foto("ok", 3)
    jpg, png = padronizar(f["foto"], segmentar(f["foto"]))
    assert jpg.size == (SAIDA, SAIDA) and png.size == (SAIDA, SAIDA)
    assert jpg.getpixel((2, 2)) == (255, 255, 255) and png.getpixel((2, 2))[3] == 0


def test_iou_perfeito_e_zero():
    m = np.zeros((10, 10), bool)
    m[2:6, 2:6] = True
    assert iou(m, m) == 1.0 and iou(m, ~m) == 0.0


def test_foto_sem_produto_levanta_erro_claro():
    with pytest.raises(ValueError, match="Nenhum produto"):
        padronizar(Image.new("RGB", (500, 500), (120, 120, 120)), np.zeros((500, 500), bool))
