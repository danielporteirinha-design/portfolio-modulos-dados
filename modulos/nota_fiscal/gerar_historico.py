"""Gera o registro de acompanhamento da IA a partir da simulacao (resultados/resultado_por_item.csv).

A decisao humana e SIMULADA: o operador simulado confirma a sugestao correta, corrige a errada,
escolhe o produto certo quando ha empate e cadastra o item novo. Em producao, quem grava a decisao
e' a tela de conferencia.
Saidas: resultados/historico_ia.jsonl e resultados/acompanhamento_ia.json
Uso:  python gerar_historico.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ.parents[1]))
sys.path.insert(0, str(RAIZ))
from comum.estilo import gravar_json  # noqa: E402
from historico_ia import Registro, resumo_mensal  # noqa: E402

VERSAO_REGRA = "pareamento-v1+memoria+empate"


def decisao_do_operador(r: pd.Series) -> str:
    if r["origem"] == "ambigua":
        return "escolheu"
    if r["origem"] == "sem_sugestao":
        return "cadastrou_novo"
    return "confirmou" if bool(r["sugestao_correta"]) else "corrigiu"


def main() -> dict:
    res = pd.read_csv(RAIZ / "resultados" / "resultado_por_item.csv")
    destino = RAIZ / "resultados" / "historico_ia.jsonl"
    destino.unlink(missing_ok=True)
    reg = Registro(destino)
    for pos, r in res.reset_index(drop=True).iterrows():
        exibida = bool(r["sugestao_exibida"])
        reg.registrar({
            "data": str(r["data"]), "nota": int(r["nota"]), "item": int(pos),
            "fornecedor": str(r["fornecedor"]), "descricao_nota": str(r["descricao_nota"]),
            "versao_regra": VERSAO_REGRA, "origem": str(r["origem"]),
            "produto_proposto": int(r["produto_proposto"]) if exibida else None,
            "score": round(float(r["score"]), 3),
            "fator_extraido": int(r["fator_extraido"]) if pd.notna(r["fator_extraido"]) else None,
            "decisao_humana": decisao_do_operador(r),
            "produto_final": int(r["produto_id_verdadeiro"]) if not bool(r["item_novo"]) else None,
        })
    eventos = reg.eventos()
    ok, pos = reg.verificar_cadeia()
    mensal = resumo_mensal(eventos)
    sai = {
        "aviso": "Registro gerado de uma simulacao: decisoes humanas simuladas, dados sinteticos.",
        "eventos": len(eventos), "cadeia_integra": ok, "hash_final": eventos[-1]["hash"],
        "limite_correcao_mensal": 0.03,
        "meses_com_alerta": [m["mes"] for m in mensal if m["alerta"]],
        "por_mes": mensal,
        "decisoes": {d: sum(e["decisao_humana"] == d for e in eventos) for d in ("confirmou", "corrigiu", "escolheu", "cadastrou_novo")},
    }
    gravar_json(RAIZ / "resultados" / "acompanhamento_ia.json", sai)
    return sai


if __name__ == "__main__":
    s = main()
    print(s["eventos"], "eventos | cadeia integra:", s["cadeia_integra"], "| alertas:", s["meses_com_alerta"], "|", s["decisoes"])
