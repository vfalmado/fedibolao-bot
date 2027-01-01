"""Validação e controle local dos horários de uma edição."""
import re
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def hora(valor):
    if not isinstance(valor, str) or not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", valor):
        raise ValueError("Horário inválido. Use HH:MM entre aspas.")
    return time.fromisoformat(valor)


def janela(limite):
    anterior = limite.replace(day=1) - timedelta(days=1)
    inicio = anterior.replace(day=min(anterior.day, limite.day))
    return inicio, limite - timedelta(days=4)


def validar(c):
    campos = "nome cw hashtag valor_jogo inicio encerramento fuso horarios contagem_dias celulas"
    if not isinstance(c, dict):
        raise ValueError("Configuração vazia ou inválida")
    if "data_limite_apostas" in c:
        if "inicio" in c or "encerramento" in c:
            raise ValueError("Use data_limite_apostas ou datas explícitas, nunca ambas")
        limite = date.fromisoformat(str(c["data_limite_apostas"]))
        c["inicio"], c["encerramento"] = janela(limite)
    for campo in campos.split():
        if c.get(campo) is None or not str(c[campo]).strip():
            raise ValueError(f"Campo obrigatório ausente: {campo}")
    for campo in ("nome", "cw", "hashtag", "fuso"):
        if not isinstance(c[campo], str):
            raise ValueError(f"Texto inválido em {campo}")
    try:
        zona = ZoneInfo(c["fuso"])
    except ZoneInfoNotFoundError:
        raise ValueError("Fuso desconhecido") from None
    for campo in ("inicio", "encerramento"):
        c[campo] = date.fromisoformat(str(c[campo]))
    c["abre"] = datetime.combine(c["inicio"], hora(c.get("hora_inicio", "00:00")), zona)
    c["fecha"] = datetime.combine(c["encerramento"], hora(c.get("hora_encerramento", "00:00")), zona)
    if "hora_encerramento" not in c:
        c["fecha"] += timedelta(days=1)
    if c["abre"] >= c["fecha"]:
        raise ValueError("Datas ou horários invertidos")
    if not isinstance(c["horarios"], list) or not c["horarios"]:
        raise ValueError("Informe uma lista de horários")
    c["horarios"] = sorted({hora(h) for h in c["horarios"]})
    refs = c["celulas"]
    if not isinstance(refs, dict) or "jogos" not in refs:
        raise ValueError("Configure celulas.jogos")
    for campo, ref in refs.items():
        coordenadas(campo, ref)
    if len(set(refs.values())) != len(refs):
        raise ValueError("Células repetidas")


def coordenadas(campo, ref):
    m = re.fullmatch(r"([A-Z]{1,3})([1-9][0-9]{0,7})", str(ref))
    if campo not in ("jogos", "arrecadacao", "participantes") or not m:
        raise ValueError(f"Referência inválida em celulas.{campo}")
    coluna = 0
    for letra in m[1]:
        coluna = coluna * 26 + ord(letra) - 64
    return int(m[2]) - 1, coluna - 1


def turnos(c, desde, agora):
    dia = max(desde.date(), c["inicio"])
    while dia <= min(agora.date(), c["encerramento"]):
        for h in c["horarios"]:
            instante = datetime.combine(dia, h, c["abre"].tzinfo)
            if desde <= instante <= agora and c["abre"] <= instante < c["fecha"]:
                yield instante
        dia += timedelta(days=1)


def turno_id(instante):
    return f"{instante.date()}-{instante.time()}"


def atrasos(c, desde, agora, estado):
    if estado.get("encerrado") or not c["abre"] <= agora < c["fecha"]:
        return []
    desde = max(desde, agora - timedelta(hours=48))
    feitos = set(estado.get("eventos", []))
    return [turno_id(t) for t in turnos(c, desde, agora - timedelta(minutes=60))
            if turno_id(t) not in feitos]


def reducoes(estado, dados):
    from decimal import Decimal
    return [k for k in ("jogos", "arrecadacao")
            if k in dados and estado.get(k) is not None and dados[k] < Decimal(estado[k])]
