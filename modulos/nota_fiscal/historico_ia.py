"""Historico e acompanhamento do trabalho da IA (e do pareamento) na leitura de notas.

Cada sugestao do sistema e cada decisao humana viram UM evento num registro so de acrescimo
(append-only, formato JSON Lines). Os eventos sao encadeados por hash (SHA-256): cada evento
guarda o hash do anterior, entao alterar ou apagar um evento antigo quebra a cadeia e
`verificar_cadeia` aponta a primeira posicao adulterada.

O que NAO e: nao e prova juridica nem assinatura digital. E um registro tecnico que torna
adulteracao acidental ou silenciosa detectavel. Para valor legal, consulte o contador/juridico.

Uso tipico:
    reg = Registro(caminho); reg.registrar({...}); ok, pos = reg.verificar_cadeia()
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

CAMPOS_OBRIGATORIOS = (
    "data", "nota", "item", "descricao_nota", "versao_regra", "origem",
    "produto_proposto", "score", "decisao_humana", "produto_final",
)
DECISOES = {"confirmou", "corrigiu", "escolheu", "cadastrou_novo"}
CAMPOS_PROIBIDOS = {"preco", "preco_custo", "preco_venda", "custo", "valor", "valor_unitario"}
HASH_INICIAL = "0" * 64


class ErroDeRegistro(ValueError):
    """Evento invalido (mensagem em portugues, pronta para exibir)."""


def calcular_hash(evento_sem_hash: dict, hash_anterior: str) -> str:
    corpo = json.dumps(evento_sem_hash, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256((hash_anterior + corpo).encode("utf-8")).hexdigest()


def validar(evento: dict) -> None:
    faltando = [c for c in CAMPOS_OBRIGATORIOS if c not in evento]
    if faltando:
        raise ErroDeRegistro(f"Evento incompleto: faltam {', '.join(faltando)}.")
    proibidos = CAMPOS_PROIBIDOS & {k.lower() for k in evento}
    if proibidos:
        raise ErroDeRegistro(f"Campo monetario nao pertence ao registro da IA: {', '.join(sorted(proibidos))}.")
    if evento["decisao_humana"] not in DECISOES:
        raise ErroDeRegistro(f"Decisao humana invalida: {evento['decisao_humana']!r}.")


@dataclass
class Registro:
    caminho: Path

    def __post_init__(self) -> None:
        self.caminho = Path(self.caminho)

    def eventos(self) -> list[dict]:
        if not self.caminho.exists():
            return []
        linhas = [l for l in self.caminho.read_text(encoding="utf-8").splitlines() if l.strip()]
        return [json.loads(l) for l in linhas]

    def registrar(self, evento: dict) -> dict:
        """Acrescenta um evento ao fim. Nunca reescreve o que ja foi gravado."""
        validar(evento)
        atuais = self.eventos()
        anterior = atuais[-1]["hash"] if atuais else HASH_INICIAL
        completo = {"seq": len(atuais) + 1, **{k: v for k, v in evento.items() if k not in ("seq", "hash", "hash_anterior")}}
        completo["hash_anterior"] = anterior
        completo["hash"] = calcular_hash({k: v for k, v in completo.items() if k != "hash"}, anterior)
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        with self.caminho.open("a", encoding="utf-8") as f:
            f.write(json.dumps(completo, ensure_ascii=False, sort_keys=True) + "\n")
        return completo

    def verificar_cadeia(self) -> tuple[bool, int | None]:
        """(True, None) se integra; (False, seq) na primeira posicao adulterada ou fora de ordem."""
        anterior = HASH_INICIAL
        for esperado, e in enumerate(self.eventos(), start=1):
            sem_hash = {k: v for k, v in e.items() if k != "hash"}
            if e.get("seq") != esperado or e.get("hash_anterior") != anterior or e.get("hash") != calcular_hash(sem_hash, anterior):
                return False, esperado
            anterior = e["hash"]
        return True, None


def resumo_mensal(eventos: list[dict], limite_correcao: float = 0.03) -> list[dict]:
    """Acompanhamento por mes: quanto das sugestoes exibidas foi aceito ou corrigido, e se disparou alerta.

    Sugestao exibida = origem memoria/pareamento. Empate e item novo nao contam como sugestao exibida.
    Alerta: taxa de correcao do mes acima de `limite_correcao`.
    """
    por_mes: dict[str, dict] = {}
    for e in eventos:
        m = por_mes.setdefault(e["data"][:7], {"mes": e["data"][:7], "itens": 0, "exibidas": 0, "corrigidas": 0, "ambiguas": 0, "novos": 0})
        m["itens"] += 1
        if e["origem"] in ("memoria", "pareamento"):
            m["exibidas"] += 1
            m["corrigidas"] += e["decisao_humana"] == "corrigiu"
        elif e["origem"] == "ambigua":
            m["ambiguas"] += 1
        else:
            m["novos"] += 1
    saida = []
    for mes in sorted(por_mes):
        m = por_mes[mes]
        m["taxa_correcao"] = round(m["corrigidas"] / m["exibidas"], 4) if m["exibidas"] else 0.0
        m["alerta"] = m["taxa_correcao"] > limite_correcao
        saida.append(m)
    return saida
