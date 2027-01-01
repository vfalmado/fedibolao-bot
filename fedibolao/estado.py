import json

from .base import BASE


def carregar(arquivo):
    return json.loads(arquivo.read_text()) if arquivo.exists() else {}


def salvar(arquivo, dados):
    arquivo.parent.mkdir(exist_ok=True)
    tmp = arquivo.with_suffix(".tmp")
    tmp.write_text(json.dumps(dados, indent=2, ensure_ascii=False) + "\n")
    tmp.replace(arquivo)


def alertar(texto):
    print("::warning::" + texto)
    with (BASE / "alertas.txt").open("a", encoding="utf-8") as f:
        print(texto, file=f)
