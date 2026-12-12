"""Roda os testes e regenera dados, metricas e imagens de TODOS os modulos.

Uso:  python rodar_tudo.py            (testes + regeneracao)
      python rodar_tudo.py --so-testes
Cada modulo roda em um processo proprio (os arquivos tem nomes iguais: executar.py, testar.py).
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
MODULOS = ("fluxo_caixa", "nota_fiscal", "custo_preco", "cadastro_imagem", "cameras")


def rodar(cmd: list[str], pasta: Path) -> int:
    return subprocess.run(cmd, cwd=pasta).returncode


def main() -> int:
    so_testes = "--so-testes" in sys.argv
    falhas = []
    for nome in MODULOS:
        pasta = RAIZ / "modulos" / nome
        print(f"\n=== {nome}: testes")
        if rodar([sys.executable, "-I", "-m", "pytest", "-q", "-p", "no:cacheprovider", "testar.py"], pasta):
            falhas.append(f"{nome} (testes)")
        if not so_testes:
            print(f"=== {nome}: regenerando metricas e imagens")
            if subprocess.run([sys.executable, "-I", "executar.py"], cwd=pasta, stdout=subprocess.DEVNULL).returncode:
                falhas.append(f"{nome} (executar)")
            if nome == "fluxo_caixa" and subprocess.run([sys.executable, "-I", "exportar_interativo.py"], cwd=pasta, stdout=subprocess.DEVNULL).returncode:
                falhas.append(f"{nome} (exportar_interativo)")
            if nome == "nota_fiscal":
                for extra in ("gerar_tela.py", "gerar_historico.py", "gerar_quadros.py"):  # a ordem importa: quadros leem o historico
                    if subprocess.run([sys.executable, "-I", extra], cwd=pasta, stdout=subprocess.DEVNULL).returncode:
                        falhas.append(f"{nome} ({extra})")
    print("\nResultado:", "tudo certo" if not falhas else "FALHAS em " + ", ".join(falhas))
    return 1 if falhas else 0


if __name__ == "__main__":
    raise SystemExit(main())
