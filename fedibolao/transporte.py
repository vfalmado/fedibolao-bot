import csv
import hashlib
from urllib.parse import urlsplit

import requests

from .base import exigir, variavel
from .leitura import ler_csv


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
    partes = urlsplit(link)
    exigir(not (partes.username or partes.password or partes.query or partes.fragment),
           "URL inesperada na confirmação. Confira o perfil antes de repetir.")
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
