"""FediBolão 2.0. Sem parâmetros, apenas simula."""
import csv
import hashlib
import io
import json
import os
import re
from datetime import date, datetime, time
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

import requests
import yaml

BASE = Path(__file__).resolve().parent


def exigir(condicao, mensagem):
    if not condicao:
        raise ValueError(mensagem)


def variavel(nome):
    valor = os.getenv(nome, "").strip()
    exigir(valor, f"Configure {nome}")
    return valor


def configurar(edicao):
    exigir(re.fullmatch(r"[a-z0-9][a-z0-9-]*", edicao), "Edição inválida")
    c = yaml.safe_load((BASE / "config" / f"{edicao}.yaml").read_text())
    for campo in ("inicio", "encerramento"):
        c[campo] = date.fromisoformat(str(c[campo]))
    exigir(c["inicio"] <= c["encerramento"], "Datas invertidas")
    c["horarios"] = sorted({time.fromisoformat(h) for h in c["horarios"]})
    exigir(c["horarios"] and all(not h.tzinfo and not h.second and not h.microsecond
                                 for h in c["horarios"]), "Use horários locais HH:MM")
    exigir(isinstance(c["contagem_dias"], int) and c["contagem_dias"] >= 0, "Contagem inválida")
    c["valor_jogo"] = dinheiro(str(c["valor_jogo"]))
    exigir(c["valor_jogo"] > 0, "Preço inválido")
    return c


def dinheiro(valor):
    exigir(re.fullmatch(r"[0-9]+([.,][0-9]{1,2})?", valor), "Valor monetário inválido")
    return Decimal(valor.replace(",", "."))


def reais(valor):
    return f"R$ {valor:.2f}".replace(".", ",")


def ler_csv(texto, c):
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
    if "arrecadacao" in dados:
        exigir(dados["arrecadacao"] >= dados["jogos"] * c["valor_jogo"],
               "Arrecadação insuficiente para a quantidade informada")
    dados["assinatura"] = hashlib.sha256(json.dumps(linhas).encode()).hexdigest()
    return dados


def jogos(n):
    return f"{n} jogo" if n == 1 else f"{n} jogos"


def modelo(arquivo, **campos):
    return (BASE / "modelos" / f"{arquivo}.txt").read_text().strip().format(**campos)


def mensagem(c, dados, estado, hoje, final, simular):
    campos = dict(nome=c["nome"], jogos=jogos(dados["jogos"]), hashtag=c["hashtag"],
                  link="[planilha]" if simular else variavel("PLANILHA_LINK"))
    if final:
        extra = ""
        if "participantes" in dados:
            n = dados["participantes"]
            extra += f"\nParticipantes: {n}"
        if "arrecadacao" in dados:
            extra += "\nTotal arrecadado: " + reais(dados["arrecadacao"])
        return modelo("encerramento", balanco=extra, **campos)

    tipo = "abertura"
    if "assinatura" in estado:
        tipo = "sem-alteracoes" if estado["assinatura"] == dados["assinatura"] else "atualizado"
    delta = dados["jogos"] - estado.get("jogos", dados["jogos"])
    evolucao = f"Conseguimos mais {jogos(delta)} e agora temos" if delta > 0 else "Temos"
    dias = (c["encerramento"] - hoje).days
    prazo = f"Novos membros serão aceitos até {c['encerramento']:%d/%m}."
    if dias == 0:
        prazo = "As inscrições terminam hoje!"
    elif dias <= c["contagem_dias"]:
        prazo = ("Falta 1 dia" if dias == 1 else f"Faltam {dias} dias") + " para o encerramento das inscrições."
    return modelo("inscricoes", abertura=modelo(tipo, evolucao=evolucao, **campos),
                  pix="[Pix]" if simular else variavel("CHAVE_PIX"),
                  valor=reais(c["valor_jogo"]), prazo=prazo, **campos)


def publicar(c, texto, chave):
    url = variavel("MASTODON_URL").rstrip("/")
    exigir(url.startswith("https://"), "Use HTTPS")
    resposta = requests.post(
        url + "/api/v1/statuses",
        headers={"Authorization": "Bearer " + variavel("MASTODON_TOKEN"),
                 "Idempotency-Key": hashlib.sha256(chave.encode()).hexdigest()},
        json={"status": texto, "spoiler_text": c["cw"], "visibility": "public"},
        timeout=30, allow_redirects=False)
    exigir(200 <= resposta.status_code < 300, f"Publicação falhou ({resposta.status_code})")


def executar(agora=None):
    edicao = variavel("EDICAO")
    c = configurar(edicao)
    simular = os.getenv("ENVIAR") != "sim"
    if not simular:
        exigir(os.getenv("ATIVO") == "sim", "Envios pausados")
    zona = ZoneInfo(c["fuso"])
    agora = agora.astimezone(zona) if agora else datetime.now(zona)
    hoje = agora.date()
    exigir(simular or not os.getenv("DATA_TESTE"), "Data de teste só é permitida na simulação")
    if simular and os.getenv("DATA_TESTE"):
        hoje = date.fromisoformat(os.environ["DATA_TESTE"])
    acao = os.getenv("ACAO") or "campanha"
    exigir(acao in ("campanha", "comunicado", "encerrar"), "Ação inválida")
    arquivo = BASE / "estados" / f"{edicao}.json"
    estado = json.loads(arquivo.read_text()) if arquivo.exists() else {}
    evento = "manual-" + (os.getenv("GITHUB_RUN_ID") or agora.isoformat())
    manual = evento if os.getenv("GITHUB_EVENT_NAME") != "schedule" else None
    if manual in estado.get("eventos", []):
        return
    if acao == "comunicado":
        texto = variavel("COMUNICADO")
        evento = "aviso-" + hashlib.sha256(texto.encode()).hexdigest()
    else:
        if estado.get("encerrado") or hoje < c["inicio"]:
            print("Campanha encerrada ou ainda não iniciada.")
            return
        final = acao == "encerrar" or hoje > c["encerramento"]
        if final:
            evento = "encerramento"
        if os.getenv("GITHUB_EVENT_NAME") == "schedule" and not final:
            horarios = [h for h in c["horarios"] if h <= agora.time()]
            if not horarios:
                return
            turno = f"{hoje}-{horarios[-1]}"
            if estado.get("turno") == turno:
                return
            estado["turno"] = turno
            evento = turno
        if evento in estado.get("eventos", []):
            return
        r = requests.get(variavel("PLANILHA_CSV"), timeout=30)
        r.raise_for_status()
        dados = ler_csv(r.content.decode("utf-8-sig"), c)
        texto = mensagem(c, dados, estado, hoje, final, simular)
        estado.update(jogos=dados["jogos"], assinatura=dados["assinatura"], encerrado=final)

    if simular:
        print(c["cw"], texto, sep="\n\n")
        return
    eventos = estado.setdefault("eventos", [])
    if evento in eventos:
        print("Evento já publicado.")
        return
    publicar(c, texto, f"{edicao}-{evento}")
    eventos.append(evento)
    if manual and manual != evento:
        eventos.append(manual)
    arquivo.parent.mkdir(exist_ok=True)
    tmp = arquivo.with_suffix(".tmp")
    tmp.write_text(json.dumps(estado, indent=2) + "\n")
    tmp.replace(arquivo)
    print("Publicação confirmada.")


if __name__ == "__main__":
    try:
        executar()
    except requests.RequestException:
        raise SystemExit("Falha HTTP. Verifique a planilha e a instância.") from None
