"""Contrato e protecoes da VERIFICACAO POR FOTO (ex.: "a bancada foi higienizada?").

Este arquivo NAO chama nenhum modelo. Ele define o que a resposta de um modelo precisa cumprir antes de virar aviso:

  * a resposta e um de tres estados: feito, nao_feito, nao_deu_para_ver;
  * confianca abaixo do limite vira "nao_deu_para_ver" (duvida nunca vira palpite);
  * resposta invalida, incompleta ou com estado desconhecido vira "nao_deu_para_ver";
  * "nao_feito" gera um aviso para REVISAO HUMANA: e um indicio, nunca prova, e nunca aplica penalidade sozinho;
  * a foto da verificacao e do equipamento ou ambiente, nao de pessoas (pessoas na imagem sao anonimizadas antes).
"""
from __future__ import annotations

import json
from dataclasses import dataclass

ESTADOS = ("feito", "nao_feito", "nao_deu_para_ver")
LIMITE_CONFIANCA = 0.70


@dataclass(frozen=True)
class Resultado:
    estado: str
    confianca: float
    exige_revisao_humana: bool
    motivo: str


def decidir(estado: str, confianca: float, limite: float = LIMITE_CONFIANCA) -> Resultado:
    if estado not in ESTADOS:
        return Resultado("nao_deu_para_ver", 0.0, True, "estado desconhecido na resposta")
    if not isinstance(confianca, (int, float)) or not 0.0 <= float(confianca) <= 1.0:
        return Resultado("nao_deu_para_ver", 0.0, True, "confianca invalida")
    if estado != "nao_deu_para_ver" and confianca < limite:
        return Resultado("nao_deu_para_ver", float(confianca), True, f"confianca {confianca:.2f} abaixo do limite {limite:.2f}")
    return Resultado(estado, float(confianca), estado != "feito", "ok")


def interpretar_resposta(texto_json: str, limite: float = LIMITE_CONFIANCA) -> Resultado:
    """Nunca levanta por conteudo invalido: qualquer problema vira 'nao_deu_para_ver'."""
    try:
        dados = json.loads(texto_json)
        return decidir(str(dados["estado"]), float(dados["confianca"]), limite)
    except (ValueError, KeyError, TypeError):
        return Resultado("nao_deu_para_ver", 0.0, True, "resposta fora do formato")


def aviso(resultado: Resultado, item: str) -> str | None:
    """Texto do aviso. So 'nao_feito' e 'nao_deu_para_ver' geram aviso, e sempre pedem olhar humano."""
    if resultado.estado == "feito":
        return None
    if resultado.estado == "nao_feito":
        return f"Indício de que '{item}' não foi feito (confiança {resultado.confianca:.0%}). Confira no local."
    return f"Não foi possível verificar '{item}' pela foto ({resultado.motivo}). Confira no local."
