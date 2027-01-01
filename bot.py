"""FediBolão 2.1. Sem parâmetros, apenas simula."""
import csv
import hashlib
import io
import json
import os
import re
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit

from campanha import atrasos, reducoes, turno_id, turnos, validar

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
    validar(c)
    exigir(type(c["contagem_dias"]) is int and c["contagem_dias"] >= 0, "Contagem inválida")
    c["valor_jogo"] = dinheiro(str(c["valor_jogo"]))
    exigir(c["valor_jogo"] > 0, "Preço inválido")
    exigir(next(turnos(c, c["abre"], c["fecha"]), None), "Nenhum horário dentro da campanha")
    return c


def dinheiro(valor):
    exigir(re.fullmatch(r"[0-9]+([.,][0-9]{1,2})?", valor), "Valor monetário inválido")
    return Decimal(valor.replace(",", "."))


def reais(valor):
    return f"R$ {valor:.2f}".replace(".", ",")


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
    if "hora_encerramento" in c:
        prazo += f" Horário de encerramento: {c['hora_encerramento']}."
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


    link = resposta.json().get("url")
    exigir(isinstance(link, str) and link.startswith("https://") and urlsplit(link).hostname,
           "Envio aceito sem URL válida. Confira o perfil antes de repetir.")
    return link


def planilha(c, verificar=None):
    r = requests.get(variavel("PLANILHA_CSV"), timeout=30)
    r.raise_for_status()
    return ler_csv(r.content.decode("utf-8-sig"), c, verificar)


def conexoes(c):
    falhas = []
    for servico in ("Planilha", "GoToSocial"):
        try:
            if servico == "Planilha":
                planilha(c)
            else:
                url = variavel("MASTODON_URL").rstrip("/")
                exigir(url.startswith("https://"), "Use HTTPS")
                r = requests.get(url + "/api/v1/accounts/verify_credentials",
                                 headers={"Authorization": "Bearer " + variavel("MASTODON_TOKEN")},
                                 timeout=30, allow_redirects=False)
                exigir(r.status_code == 200 and r.json().get("id"), "Autenticação inválida")
        except (ValueError, requests.RequestException, csv.Error, AttributeError):
            falhas.append(servico)
        print(servico, "falhou" if servico in falhas else "OK")
    exigir(not falhas, "Revise as conexões indicadas")


def simular_campanha(c):
    anterior = {}
    partes = ["Simulação • Dados fictícios • " + c["fuso"]]
    duracao = c["fecha"] - c["abre"]
    instantes = {c["abre"] + duracao * i / 5 for i in range(5)}
    for i in range(min(c["contagem_dias"], duracao.days) + 1):
        t = c["fecha"] - timedelta(days=i, seconds=1)
        if t > c["abre"] + duracao * 4 / 5:
            instantes.add(t)
    for i, t in enumerate(sorted(instantes | {c["fecha"]})):
        n = 10 if i == 0 else 25 if i <= 3 else 25 + (i - 3) * 5
        dados = dict(jogos=n, assinatura=str(i if i != 2 else 1))
        if "participantes" in c["celulas"]:
            dados["participantes"] = 4 + (i if i != 2 else 1)
        if "arrecadacao" in c["celulas"]:
            dados["arrecadacao"] = c["valor_jogo"] * n
        texto = mensagem(c, dados, anterior, t.date(), t == c["fecha"], True)
        partes.append(f"{t:%d/%m/%Y %H:%M:%S}\nCW: {c['cw']}\n\n{texto}")
        anterior = dados
    (BASE / "simulacao.txt").write_text("\n\n".join(partes) + "\n", encoding="utf-8")


def salvar(arquivo, dados):
    arquivo.parent.mkdir(exist_ok=True)
    tmp = arquivo.with_suffix(".tmp")
    tmp.write_text(json.dumps(dados, indent=2, ensure_ascii=False) + "\n")
    tmp.replace(arquivo)


def alertar(texto):
    print("::warning::" + texto)
    with (BASE / "alertas.txt").open("a", encoding="utf-8") as f:
        print(texto, file=f)


def executar(agora=None):
    acao = os.getenv("ACAO") or "campanha"
    automatico = os.getenv("GITHUB_EVENT_NAME") == "schedule"
    ativo = os.getenv("ATIVO") == "sim"
    enviar = os.getenv("ENVIAR") == "sim"
    caminho = BASE / "agenda.json"
    agenda = json.loads(caminho.read_text()) if caminho.exists() else {}
    if automatico:
        if not agenda or not ativo or not enviar:
            return
        acao = "campanha"
    elif acao in ("pausar", "status"):
        if acao == "pausar":
            salvar(caminho, {})
            agenda = {}
        print("Agenda:", agenda.get("edicao", "pausada"), "| Envios:", "liberados" if ativo else "bloqueados")
        return
    edicao = agenda["edicao"] if automatico else variavel("EDICAO")
    c = configurar(edicao)
    zona = c["abre"].tzinfo
    agora = agora.astimezone(zona) if agora else datetime.now(zona)
    if acao == "simular-campanha":
        return simular_campanha(c)
    if acao == "validar":
        print("Configuração válida")
        return
    if acao == "conexoes":
        return conexoes(c)
    exigir(acao in ("ativar", "campanha", "comunicado", "encerrar"), "Ação inválida")
    exigir(not enviar or ativo, "Envios pausados")
    exigir(not enviar or edicao != "modelo", "Copie o modelo para uma nova edição")
    if os.getenv("DATA_TESTE"):
        exigir(not enviar, "Data de teste só é permitida na simulação")
        agora = datetime.fromisoformat(os.environ["DATA_TESTE"]).replace(tzinfo=zona)
    arquivo = BASE / "estados" / f"{edicao}.json"
    estado = json.loads(arquivo.read_text()) if arquivo.exists() else {}
    if acao == "ativar":
        exigir(not os.getenv("GITHUB_RUN_ATTEMPT") or os.getenv("GITHUB_RUN_ATTEMPT") == "1",
               "Para reativar, inicie uma nova execução")
        exigir(enviar and not estado.get("encerrado") and agora < c["fecha"], "Ativação não autorizada")
        exigir(not agenda, "Pause a agenda atual antes de ativar outra")
        conexoes(c)
        variavel("PLANILHA_LINK")
        variavel("CHAVE_PIX")
        salvar(caminho, dict(edicao=edicao, desde=agora.isoformat()))
        print("Agenda ativada para", edicao)
        return
    eventos = estado.setdefault("eventos", [])
    manual = None if automatico else "manual-" + (os.getenv("GITHUB_RUN_ID") or agora.isoformat())
    if manual in eventos:
        return
    evento = manual
    if acao == "comunicado":
        texto = variavel("COMUNICADO")
        evento = "aviso-" + hashlib.sha256(texto.encode()).hexdigest()
    else:
        if estado.get("encerrado") or agora < c["abre"]:
            print("Campanha encerrada ou ainda não iniciada.")
            return
        final = acao == "encerrar" or agora >= c["fecha"]
        if final:
            evento = "encerramento"
        elif automatico:
            desde = datetime.fromisoformat(agenda["desde"]).astimezone(zona)
            faltas = atrasos(c, desde, agora, estado)
            if faltas:
                alertar(f"{edicao} — sem confirmação após 60 min: " + ", ".join(faltas))
            horarios = list(turnos(c, max(desde, agora.replace(hour=0, minute=0, second=0, microsecond=0)), agora))
            if not horarios:
                return
            evento = turno_id(horarios[-1])
        if evento in eventos:
            return

        def verificar(dados):
            quedas = reducoes(estado, dados)
            if quedas and enviar:
                alertar(f"{edicao} — redução em " + ", ".join(quedas))

        dados = planilha(c, verificar)
        texto = mensagem(c, dados, estado, agora.date(), final, not enviar)
        estado.update(jogos=dados["jogos"], assinatura=dados["assinatura"], encerrado=final)
        if "arrecadacao" in dados:
            estado["arrecadacao"] = str(dados["arrecadacao"])
    if not enviar:
        print(c["cw"], texto, sep="\n\n")
        return
    if evento in eventos:
        return
    link = publicar(c, texto, f"{edicao}-{evento}")
    eventos.append(evento)
    if manual and manual != evento:
        eventos.append(manual)
    estado.setdefault("historico", []).append(dict(evento=evento, url=link, fuso=c["fuso"],
                                                  data=datetime.now(zona).isoformat()))
    salvar(arquivo, estado)
    print("Publicação confirmada.")


if __name__ == "__main__":
    try:
        executar()
    except requests.RequestException:
        raise SystemExit("Falha HTTP. Verifique a planilha e a instância.") from None
