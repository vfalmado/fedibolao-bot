import os
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]


def exigir(condicao, mensagem):
    if not condicao:
        raise ValueError(mensagem)


def variavel(nome):
    valor = os.getenv(nome, "").strip()
    exigir(valor, f"Configure {nome}")
    return valor
