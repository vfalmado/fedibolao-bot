from datetime import timedelta

from .base import BASE, variavel


def reais(valor):
    return f"R$ {valor:.2f}".replace(".", ",")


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
