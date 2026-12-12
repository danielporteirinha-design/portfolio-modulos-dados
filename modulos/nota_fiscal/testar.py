"""Testes do modulo de nota fiscal. Uso: python -m pytest modulos/nota_fiscal -q"""
import json

import pytest

from historico_ia import ErroDeRegistro, Registro, resumo_mensal

from camada_ia import LIMITE_CONFIANCA, aplicar_guardrails, montar_pedido
from pareamento import MemoriaFornecedor, Produto, extrair_fator_caixa, sugerir

CATALOGO = [
    Produto(1, "Refrigerante Cola Zero 200ml vidro", "Bebidas"),
    Produto(2, "Refrigerante Cola 2l pet", "Bebidas"),
    Produto(3, "Farinha de Trigo Tipo 1 Campo Bom 1kg", "Mercearia"),
]


def _resposta(*sugestoes):
    return json.dumps({"sugestoes": list(sugestoes)})


def test_abreviatura_do_comercio_acha_o_produto():
    melhor, _ = sugerir("REFRI COLA ZERO 200ML VD", CATALOGO)[0]
    assert melhor.id == 1


def test_tamanho_diferente_nao_vence():
    melhor, _ = sugerir("REFRI COLA 2L PET", CATALOGO)[0]
    assert melhor.id == 2


def test_fator_de_caixa_na_descricao():
    assert extrair_fator_caixa("IOGURTE NAT 170G COPO C/12") == 12
    assert extrair_fator_caixa("QUEIJO MUSS FAT 200G") is None


def test_memoria_por_fornecedor():
    m = MemoriaFornecedor()
    m.lembrar("Fornecedor A", "REFRI COLA ZERO", 1)
    assert m.consultar("Fornecedor A", "REFRI COLA ZERO") == 1
    assert m.consultar("Fornecedor B", "REFRI COLA ZERO") is None


def test_pedido_a_ia_nunca_leva_preco_ou_custo():
    pedido = montar_pedido(["REFRI COLA"], [{"id": 1, "nome": "Cola", "categoria": "Bebidas", "preco_custo": 9.9}])
    assert "preco" not in json.dumps(pedido) and "9.9" not in json.dumps(pedido)


def test_id_fora_do_catalogo_e_descartado():
    s = aplicar_guardrails(_resposta({"item": 0, "produto_id": 999, "confianca": 0.99}), {1, 2, 3}, 1)[0]
    assert s.produto_id is None and s.motivo_descarte == "id_fora_do_catalogo"


def test_duvida_nao_vira_palpite():
    s = aplicar_guardrails(_resposta({"item": 0, "produto_id": 1, "confianca": LIMITE_CONFIANCA - 0.01}), {1}, 1)[0]
    assert s.produto_id is None and s.motivo_descarte == "confianca_baixa"


def test_campos_de_preco_na_resposta_sao_ignorados():
    s = aplicar_guardrails(_resposta({"item": 0, "produto_id": 1, "confianca": 0.9, "preco_custo": 1.0, "valor": 2}), {1}, 1)[0]
    assert s.produto_id == 1 and not hasattr(s, "preco_custo")


@pytest.mark.parametrize("ruim", ["", "nao e json", "{}", '{"sugestoes": 3}', "[]"])
def test_resposta_invalida_nunca_levanta(ruim):
    r = aplicar_guardrails(ruim, {1}, 2)
    assert len(r) == 2 and all(s.produto_id is None for s in r)


def test_item_ausente_na_resposta_fica_sem_sugestao():
    r = aplicar_guardrails(_resposta({"item": 0, "produto_id": 1, "confianca": 0.95}), {1}, 3)
    assert r[0].produto_id == 1 and r[1].motivo_descarte == "ausente_na_resposta"


def test_fator_absurdo_e_ignorado():
    s = aplicar_guardrails(_resposta({"item": 0, "produto_id": 1, "confianca": 0.9, "unidades_por_embalagem": 100000}), {1}, 1)[0]
    assert s.unidades_por_embalagem is None


def test_empate_no_topo_nao_preenche_e_mostra_opcoes():
    import pandas as pd

    from executar import simular_operador

    produtos = [Produto(1, "Refrigerante Cola 350ml lata", "Bebidas"), Produto(2, "Refrigerante Guaraná 350ml lata", "Bebidas")]
    notas = pd.DataFrame([{"nota": 1, "data": "2026-01-01", "fornecedor": "F", "descricao_nota": "REFR 350ML LATA", "unidade_nota": "UN",
                           "unidades_por_embalagem_real": 1, "produto_id_verdadeiro": 1, "item_novo": False}])
    com = simular_operador(notas, produtos).iloc[0]
    sem = simular_operador(notas, produtos, bloquear_empate=False).iloc[0]
    assert com["origem"] == "ambigua" and not com["sugestao_exibida"]
    assert sem["sugestao_exibida"]   # sem a regra o sistema chutaria um dos dois


def _ev(**extra):
    base = dict(data="2026-03-02", nota=1, item=0, descricao_nota="REFRI COLA 2L", versao_regra="v1", origem="pareamento",
                produto_proposto=3, score=0.9, decisao_humana="confirmou", produto_final=3)
    base.update(extra)
    return base


def test_cadeia_integra_apos_registrar(tmp_path):
    r = Registro(tmp_path / "h.jsonl")
    for i in range(5):
        r.registrar(_ev(item=i))
    assert r.verificar_cadeia() == (True, None)


def test_alterar_evento_antigo_quebra_a_cadeia_na_posicao_certa(tmp_path):
    r = Registro(tmp_path / "h.jsonl")
    for i in range(5):
        r.registrar(_ev(item=i))
    linhas = r.caminho.read_text(encoding="utf-8").splitlines()
    e = json.loads(linhas[2]); e["decisao_humana"] = "corrigiu"
    linhas[2] = json.dumps(e, ensure_ascii=False, sort_keys=True)
    r.caminho.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    assert r.verificar_cadeia() == (False, 3)


def test_apagar_evento_do_meio_e_detectado(tmp_path):
    r = Registro(tmp_path / "h.jsonl")
    for i in range(4):
        r.registrar(_ev(item=i))
    linhas = r.caminho.read_text(encoding="utf-8").splitlines()
    del linhas[1]
    r.caminho.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    assert r.verificar_cadeia()[0] is False


def test_registro_vazio_e_integro(tmp_path):
    assert Registro(tmp_path / "nao_existe.jsonl").verificar_cadeia() == (True, None)


def test_campo_monetario_e_recusado(tmp_path):
    with pytest.raises(ErroDeRegistro):
        Registro(tmp_path / "h.jsonl").registrar(_ev(preco_custo=12.5))


def test_evento_incompleto_e_decisao_invalida_sao_recusados(tmp_path):
    r = Registro(tmp_path / "h.jsonl")
    with pytest.raises(ErroDeRegistro):
        r.registrar({"data": "2026-03-02"})
    with pytest.raises(ErroDeRegistro):
        r.registrar(_ev(decisao_humana="aprovou_sozinho"))
    assert r.eventos() == []


def test_alerta_dispara_quando_correcoes_passam_do_limite():
    ev = [_ev(item=i, decisao_humana="corrigiu" if i < 5 else "confirmou") for i in range(100)]
    mes = resumo_mensal(ev)[0]
    assert mes["taxa_correcao"] == 0.05 and mes["alerta"] is True


def test_alerta_nao_dispara_dentro_do_limite_e_empate_nao_conta_como_sugestao():
    ev = [_ev(item=i) for i in range(98)] + [_ev(item=98, decisao_humana="corrigiu"), _ev(item=99, origem="ambigua", decisao_humana="escolheu")]
    mes = resumo_mensal(ev)[0]
    assert mes["exibidas"] == 99 and mes["ambiguas"] == 1 and mes["alerta"] is False


def test_tarja_e_opaca_e_nao_altera_o_resto(tmp_path):
    from PIL import Image
    from censurar_imagem import COR_TARJA, tarjar
    ent = tmp_path / "e.png"
    Image.effect_noise((60, 40), 50).convert("RGB").save(ent)
    saida = tarjar(ent, tmp_path / "s.png", [(10, 5, 30, 15)])
    a, b = Image.open(ent).convert("RGB"), Image.open(saida)
    assert all(b.getpixel((x, y)) == COR_TARJA for x in range(10, 30) for y in range(5, 15))
    assert b.getpixel((50, 30)) == a.getpixel((50, 30))


def test_tarja_recusa_regiao_fora_da_imagem(tmp_path):
    from PIL import Image
    from censurar_imagem import tarjar
    ent = tmp_path / "e.png"
    Image.new("RGB", (20, 20), "white").save(ent)
    with pytest.raises(ValueError):
        tarjar(ent, tmp_path / "s.png", [(0, 0, 99, 99)])
