import csv
import hashlib
import io
import json
import os
import re
from pathlib import Path

import requests

CELULA_JOGOS = "E2"
ESTADO = Path(__file__).resolve().with_name("fedi-bolao.estado")


def ler_celula(linhas, endereco):
    letras, linha = re.fullmatch(r"([A-Z]+)([1-9]\d*)", endereco).groups()
    coluna = 0
    for letra in letras:
        coluna = coluna * 26 + ord(letra) - ord("A") + 1
    return linhas[int(linha) - 1][coluna - 1].strip()


def salvar_estado(assinatura):
    temporario = ESTADO.with_suffix(".tmp")
    temporario.write_text(assinatura, encoding="utf-8")
    temporario.replace(ESTADO)


def main():
    resposta = requests.get(os.environ["PLANILHA_CSV"], timeout=30)
    resposta.raise_for_status()
    linhas = list(csv.reader(io.StringIO(resposta.content.decode("utf-8-sig"))))

    quantidade = ler_celula(linhas, CELULA_JOGOS)
    if not re.fullmatch(r"[0-9]+", quantidade):
        raise ValueError(f"{CELULA_JOGOS} precisa conter um número inteiro sem separadores")

    assinatura = hashlib.sha256(json.dumps(linhas).encode()).hexdigest()
    if not ESTADO.exists():
        salvar_estado(assinatura)
        return

    anterior = ESTADO.read_text(encoding="utf-8").strip()
    if assinatura == anterior:
        return

    mensagem = f"""Planilha de prestação de contas foi atualizada e agora temos o suficiente para {quantidade} jogos!
Permanecemos com duas pessoas não identificadas. Por favor, manifestem-se: Anderson N R e Ronaldo e S V!

Chave Pix: {os.environ["CHAVE_PIX"]}
Valor de cada jogo: R$ 6,00
Favor enviar o comprovante na DM do @vitu@vitu.social.br pra registrar sua participação.

Novos membros serão aceitos até 27/12

Acompanhem pela tag: #FediBolão

:sheets: {os.environ["PLANILHA_LINK"]}"""

    instancia = os.environ["MASTODON_URL"].rstrip("/")
    resposta = requests.post(
        f"{instancia}/api/v1/statuses",
        headers={
            "Authorization": f"Bearer {os.environ['MASTODON_TOKEN']}",
            "Idempotency-Key": f"{anterior}-{assinatura}",
        },
        json={
            "status": mensagem,
            "spoiler_text": "Atualização FediBolão 2026 :loterias:",
            "visibility": "public",
        },
        timeout=30,
    )
    resposta.raise_for_status()
    salvar_estado(assinatura)


if __name__ == "__main__":
    main()
