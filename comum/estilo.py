"""Estilo visual e utilitarios compartilhados pelos modulos de demonstracao.

Todos os dados deste repositorio sao SINTETICOS (gerados por semente fixa).
Nenhum numero aqui representa uma empresa, cliente, fornecedor ou pessoa real.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

PALETA = {
    "tinta": "#1E293B",
    "texto_suave": "#64748B",
    "grade": "#E7EBF0",
    "fundo": "#ffffff",
    "mel": "#4F7C82",
    "mel_escuro": "#3C6167",
    "dourado": "#E0A94A",
    "dourado_forte": "#B7791F",
    "chocolate": "#0F172A",
    "azul": "#2563EB",
    "verde": "#1E7E34",
    "vermelho": "#C0392B",
    "cinza": "#94A3B8",
    "mel_claro": "#EEF4F5",
}

AVISO_SINTETICO = "Dados sintéticos para demonstração"


def aplicar_estilo() -> None:
    """Aplica um estilo unico a todos os graficos."""
    plt.rcParams.update(
        {
            "figure.facecolor": PALETA["fundo"],
            "axes.facecolor": PALETA["fundo"],
            "axes.edgecolor": PALETA["grade"],
            "axes.labelcolor": PALETA["texto_suave"],
            "axes.titleweight": "bold",
            "axes.titlesize": 15,
            "axes.titlelocation": "left",
            "axes.spines.top": False,
            "axes.spines.right": False,
            "xtick.color": PALETA["texto_suave"],
            "ytick.color": PALETA["texto_suave"],
            "grid.color": PALETA["grade"],
            "grid.linewidth": 0.8,
            "font.family": "DejaVu Sans",
            "font.size": 11,
            "legend.frameon": False,
        }
    )


def salvar_figura(fig, caminho: Path, rodape: str = AVISO_SINTETICO) -> None:
    """Salva a figura em PNG (2x) com rodape de aviso de dados sinteticos."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    fig.text(0.01, 0.005, rodape, fontsize=8.5, color=PALETA["cinza"], ha="left", va="bottom")
    fig.savefig(caminho, dpi=150, bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)


def gravar_json(caminho: Path, dados: dict) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")


def brl(valor: float) -> str:
    """Formata numero como moeda brasileira (R$ 1.234,56)."""
    texto = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


def pct(valor: float, casas: int = 1) -> str:
    return f"{valor * 100:.{casas}f}".replace(".", ",") + "%"
