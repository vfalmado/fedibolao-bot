import csv
import hashlib
import io
import json
import re
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import yaml

from .base import BASE, exigir
from .campanha import coordenadas, validar, turnos
from .estado import alertar


def configurar(edicao):
    exigir(re.fullmatch(r"[a-z0-9][a-z0-9-]*", edicao), "Edição inválida")
    c = yaml.safe_load((BASE / "config" / f"{edicao}.yaml").read_text())
    validar(c)
    c["edicao"] = edicao
    exigir(type(c.get("verificar_exportacao", False)) is bool, "Use true ou false em verificar_exportacao")
    if c.get("verificar_exportacao"):
        exigir("data_limite_apostas" in c, "Informe o prazo das apostas")
        exigir(set(c["celulas"]) == {"jogos", "participantes", "arrecadacao"}, "Confira os indicadores")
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
        linha, coluna = coordenadas(campo, endereco)
        try:
            valor = linhas[linha][coluna].strip()
        except IndexError:
            valor = ""
        if c.get("verificar_exportacao"):
            exigir(valor, f"Indicador ausente em {endereco}")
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
        exigir(dados["jogos"] == int(dados["arrecadacao"] // c["valor_jogo"]),
               "Quantidade de jogos inferior à possível")
    if c.get("verificar_exportacao"):
        verificar_exportacao(linhas, c)
    dados["assinatura"] = hashlib.sha256(json.dumps(dados, sort_keys=True, default=str).encode()).hexdigest()
    return dados


def verificar_exportacao(linhas, c):
    exigir(len(linhas) >= 8 and all(len(l) >= 2 for l in linhas[4:8]),
           "Atualize a prestação com o script 2.3.1")
    edicao, preco, prazo, instante = (l[1].strip() for l in linhas[4:8])
    exigir(edicao == c["edicao"], "Edição divergente")
    exigir(preco == str(int(c["valor_jogo"] * 100)), "Preço divergente")
    exigir(prazo == "D-" + str(c["data_limite_apostas"]), "Prazo divergente")
    exportada = datetime.fromisoformat(instante.replace("Z", "+00:00"))
    exigir(exportada.tzinfo, "Exportação sem fuso")
    idade = datetime.now(timezone.utc) - exportada
    exigir(idade >= -timedelta(minutes=5), "Exportação no futuro")
    if idade > timedelta(hours=24):
        alertar("Prestação sem atualização há mais de 24 horas. Confira a exportação manual.")
