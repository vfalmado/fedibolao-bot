import hashlib
import os
from datetime import datetime

from .base import BASE, exigir, variavel
from .campanha import atrasos, reducoes, turno_id, turnos
from .estado import alertar, carregar, salvar
from .leitura import configurar
from .textos import mensagem, simular_campanha
from .transporte import conexoes, planilha, publicar


def evento_agendado(c, agenda, agora, estado):
    desde = datetime.fromisoformat(agenda["desde"]).astimezone(c["abre"].tzinfo)
    faltas = atrasos(c, desde, agora, estado)
    if faltas:
        alertar(f"{c['edicao']} — sem confirmação após 60 min: " + ", ".join(faltas))
    inicio = max(desde, agora.replace(hour=0, minute=0, second=0, microsecond=0))
    horarios = list(turnos(c, inicio, agora))
    return turno_id(horarios[-1]) if horarios else None


def executar(agora=None):
    acao = os.getenv("ACAO") or "campanha"
    automatico = os.getenv("GITHUB_EVENT_NAME") == "schedule"
    ativo = os.getenv("ATIVO") == "sim"
    enviar = os.getenv("ENVIAR") == "sim"
    caminho = BASE / "agenda.json"
    agenda = carregar(caminho)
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
        print(f"Configuração válida de {c['abre']:%d/%m/%Y %H:%M} até {c['fecha']:%d/%m/%Y %H:%M} (fim exclusivo, {zona})")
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
    estado = carregar(arquivo)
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
            evento = evento_agendado(c, agenda, agora, estado)
            if not evento:
                return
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
