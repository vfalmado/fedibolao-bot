import csv
import hashlib
import io
import json
import re
from decimal import Decimal

import yaml

from .base import BASE, exigir
from .campanha import validar, turnos


def configurar(edicao):
    exigir(re.fullmatch(r"[a-z0-9][a-z0-9-]*", edicao), "Edição inválida")
    c = yaml.safe_load((BASE / "config" / f"{edicao}.yaml").read_text())
    validar(c)
    exigir(type(c["contagem_dias"]) is int and c["contagem_dias"] >= 0, "Contagem inválida")
    c["valor_jogo"] = dinheiro(str(c["valor_jogo"]))
    exigir(c["valor_jogo"] > 0, "Preço inválido")
    exigir(next(turnos(c, c["abre"], c["fecha"]), None), "Nenhum horário dentro da campanha")
    return c


def dinheiro(valor):
    exigir(re.fullmatch(r"[0-9]+([.,][0-9]{1,2})?", valor), "Valor monetário inválido")
    return Decimal(valor.replace(",", "."))


def ler_csv(texto, c, verificar=None):
    linhas = list(csv.reader(io.StringIO(texto), strict=True))
    dados = {}
    for campo, endereco in c["celulas"].items():
        exigir(campo in ("jogos", "participantes", "arrecadacao"), "Indicador desconhecido")
        m = re.fullmatch(r"([A-Z]+)([1-9][0-9]*)", endereco)
        exigir(m, f"Endereço inválido para {campo}")
        coluna = 0
        for letra in m[1]:
            coluna = coluna * 26 + ord(letra) - 64
        try:
            valor = linhas[int(m[2]) - 1][coluna - 1].strip()
        except IndexError:
            valor = ""
        if not valor and campo != "jogos":
            continue
        if campo == "arrecadacao":
            dados[campo] = dinheiro(valor)
        else:
            exigir(re.fullmatch("[0-9]+", valor), f"Esperado inteiro em {endereco}")
            dados[campo] = int(valor)
    exigir("jogos" in dados, "Configure a célula de jogos")
    if verificar:
        verificar(dados)
    if "arrecadacao" in dados:
        exigir(dados["arrecadacao"] >= dados["jogos"] * c["valor_jogo"],
               "Arrecadação insuficiente para a quantidade informada")
    dados["assinatura"] = hashlib.sha256(json.dumps(linhas).encode()).hexdigest()
    return dados
