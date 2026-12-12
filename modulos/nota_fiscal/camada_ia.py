"""Contrato e protecoes (guardrails) da camada de IA para pareamento de itens.

IMPORTANTE: este arquivo NAO chama nenhum modelo. Ele define o contrato de entrada e
saida e as regras que toda resposta de IA precisa cumprir antes de chegar ao operador:

  * a IA so pode escolher produtos do catalogo enviado (id fora do catalogo e descartado);
  * duvida nunca vira palpite: confianca abaixo do limite vira "sem sugestao";
  * preco e custo NUNCA vem da IA: qualquer campo monetario na resposta e removido;
  * a resposta so e uma sugestao: o operador confirma antes de qualquer gravacao;
  * se a IA falhar, estourar o tempo ou nao estiver configurada, usa-se o pareamento deterministico.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

CAMPOS_PROIBIDOS = {"preco", "preco_custo", "preco_venda", "custo", "valor", "valor_unitario", "price", "cost"}
LIMITE_CONFIANCA = 0.70


@dataclass(frozen=True)
class Sugestao:
    item: int
    produto_id: int | None
    confianca: float
    unidades_por_embalagem: int | None
    motivo_descarte: str | None = None


def montar_pedido(itens_sem_produto: list[str], catalogo: list[dict]) -> dict:
    """Pedido enviado ao modelo: itens + catalogo (id, nome, categoria). Nunca inclui preco ou custo."""
    return {
        "instrucao": "Escolha, para cada item, o produto do catalogo que e exatamente aquele item, ou null. Nao invente ids.",
        "itens": [{"item": i, "descricao": d} for i, d in enumerate(itens_sem_produto)],
        "catalogo": [{k: p[k] for k in ("id", "nome", "categoria")} for p in catalogo],
    }


def aplicar_guardrails(resposta_json: str, ids_catalogo: set[int], total_itens: int) -> list[Sugestao]:
    """Valida a resposta do modelo e devolve somente sugestoes seguras. Nunca levanta por conteudo invalido."""
    try:
        bruto = json.loads(resposta_json)
        itens = bruto["sugestoes"]
        if not isinstance(itens, list):
            raise TypeError("sugestoes nao e lista")
    except (json.JSONDecodeError, KeyError, TypeError):
        return [Sugestao(i, None, 0.0, None, "resposta_invalida") for i in range(total_itens)]

    por_item: dict[int, Sugestao] = {}
    for entrada in itens:
        if not isinstance(entrada, dict) or not isinstance(entrada.get("item"), int) or not 0 <= entrada["item"] < total_itens:
            continue
        entrada = {k: v for k, v in entrada.items() if k.lower() not in CAMPOS_PROIBIDOS}
        pid, conf = entrada.get("produto_id"), entrada.get("confianca", 0.0)
        fator = entrada.get("unidades_por_embalagem")
        fator = fator if isinstance(fator, int) and 1 <= fator <= 500 else None
        if not isinstance(conf, (int, float)) or not 0 <= conf <= 1:
            por_item[entrada["item"]] = Sugestao(entrada["item"], None, 0.0, fator, "confianca_invalida")
        elif pid is None:
            por_item[entrada["item"]] = Sugestao(entrada["item"], None, float(conf), fator, "sem_correspondencia")
        elif pid not in ids_catalogo:
            por_item[entrada["item"]] = Sugestao(entrada["item"], None, float(conf), fator, "id_fora_do_catalogo")
        elif conf < LIMITE_CONFIANCA:
            por_item[entrada["item"]] = Sugestao(entrada["item"], None, float(conf), fator, "confianca_baixa")
        else:
            por_item[entrada["item"]] = Sugestao(entrada["item"], int(pid), float(conf), fator)
    return [por_item.get(i, Sugestao(i, None, 0.0, None, "ausente_na_resposta")) for i in range(total_itens)]
