"""Pareamento de itens de nota fiscal com o cadastro de produtos (sem IA, sem rede).

Esta e a camada deterministica: serve de base e de plano B quando a camada de IA
nao esta disponivel. A decisao final e sempre do operador.

Etapas:
  1. normalizar (minusculas, sem acento) e expandir abreviaturas do comercio;
  2. extrair tamanho (200 ml, 1 kg), embalagem (vidro, lata, pet) e fator de caixa (C/12, 6X);
  3. pontuar cada produto do cadastro (Jaccard ponderado + bonus/penalidade de tamanho e embalagem);
  4. devolver os melhores candidatos com a pontuacao.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

ABREVIATURAS = {
    "refri": "refrigerante", "refr": "refrigerante", "guar": "guarana", "choc": "chocolate", "achoc": "achocolatado",
    "bisc": "biscoito", "rech": "recheado", "muss": "mussarela", "pres": "presunto", "fat": "fatiado", "integ": "integral",
    "desn": "desnatado", "crem": "cremoso", "ac": "acucar", "vd": "vidro", "lt": "lata", "pct": "pacote", "far": "farinha",
    "trg": "trigo", "ref": "refinado", "marg": "margarina", "mant": "manteiga", "req": "requeijao", "cond": "condensado",
    "ferm": "fermento", "biol": "biologico", "quim": "quimico", "nat": "natural", "ag": "agua", "min": "mineral",
    "lar": "laranja", "tp": "tipo", "uht": "uht", "pt": "pote", "cp": "copo", "descart": "descartavel", "guard": "guardanapo",
    "sac": "sacola", "plast": "plastica", "br": "branca", "sol": "soja", "cacau": "cacau",
}
PALAVRAS_VAZIAS = {"de", "do", "da", "em", "e", "a", "o", "un", "und", "unid", "cx", "fd", "kg", "g", "ml", "l", "lt", "x"}
EMBALAGENS = {"vidro", "lata", "pet", "caixa", "pacote", "pote", "copo", "sache"}
PESO_TOKEN_MARCA = 1.0

RE_TAMANHO = re.compile(r"(\d+(?:[.,]\d+)?)\s*(ml|l|kg|g|lt|litro|litros)\b")
RE_FATOR = re.compile(r"(?:\bc/\s*(\d{1,3})\b|\b(\d{1,3})\s*x\b|\bcx\s*(\d{1,3})\b|\bfd\s*(\d{1,3})\b)")


def normalizar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", sem_acento.lower()).strip()


def extrair_tamanho(texto: str) -> tuple[float, str] | None:
    """Devolve (valor, unidade) padronizada em ml ou g; None se nao houver."""
    achou = RE_TAMANHO.search(normalizar(texto).replace("c/", " c/ "))
    if not achou:
        return None
    valor = float(achou.group(1).replace(",", "."))
    unidade = achou.group(2)
    if unidade in ("l", "lt", "litro", "litros"):
        return valor * 1000, "ml"
    if unidade == "kg":
        return valor * 1000, "g"
    return valor, unidade


def extrair_fator_caixa(texto: str) -> int | None:
    """Fator embutido na descricao ('C/12', '6X', 'CX12'); None se nao houver (o sistema pergunta ao operador)."""
    achou = RE_FATOR.search(normalizar(texto))
    if not achou:
        return None
    return int(next(g for g in achou.groups() if g))


def tokens_expandidos(texto: str) -> list[str]:
    base = normalizar(texto)
    base = re.sub(r"\bs/\s*", "sem ", base)
    base = re.sub(r"\bc/\s*(?!\d)", "com ", base)
    base = RE_FATOR.sub(" ", base)
    base = RE_TAMANHO.sub(" ", base)
    saida = []
    for t in re.findall(r"[a-z]+", base):
        t = ABREVIATURAS.get(t, t)
        if t not in PALAVRAS_VAZIAS:
            saida.append(t)
    return saida


@dataclass
class Produto:
    id: int
    nome: str
    categoria: str
    unidade_venda: str = "un"
    _tokens: list[str] = field(default_factory=list, repr=False)
    _tamanho: tuple[float, str] | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        self._tokens = tokens_expandidos(self.nome)
        self._tamanho = extrair_tamanho(self.nome)


def pontuar(descricao: str, produto: Produto) -> float:
    a = set(tokens_expandidos(descricao))
    b = set(produto._tokens)
    if not a or not b:
        return 0.0
    base = len(a & b) / len(a | b)
    tam_a, tam_b = extrair_tamanho(descricao), produto._tamanho
    if tam_a and tam_b:
        base += 0.25 if tam_a == tam_b else -0.35
    emb_a, emb_b = a & EMBALAGENS, b & EMBALAGENS
    if emb_a and emb_b:
        base += 0.10 if emb_a & emb_b else -0.15
    return max(0.0, min(1.0, base))


def sugerir(descricao: str, catalogo: list[Produto], n: int = 3) -> list[tuple[Produto, float]]:
    pontuados = [(p, pontuar(descricao, p)) for p in catalogo]
    return sorted(pontuados, key=lambda x: x[1], reverse=True)[:n]


class MemoriaFornecedor:
    """Lembra a ligacao (fornecedor, descricao da nota) -> produto depois que o operador confirma."""

    def __init__(self) -> None:
        self._mapa: dict[tuple[str, str], int] = {}

    def consultar(self, fornecedor: str, descricao: str) -> int | None:
        return self._mapa.get((fornecedor, normalizar(descricao)))

    def lembrar(self, fornecedor: str, descricao: str, produto_id: int) -> None:
        self._mapa[(fornecedor, normalizar(descricao))] = produto_id

    def __len__(self) -> int:
        return len(self._mapa)
