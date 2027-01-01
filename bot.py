"""Ponto de entrada do FediBolão 2.2."""
import requests

from fedibolao.app import executar


if __name__ == "__main__":
    try:
        executar()
    except requests.RequestException:
        raise SystemExit("Falha HTTP. Verifique a planilha e a instância.") from None
