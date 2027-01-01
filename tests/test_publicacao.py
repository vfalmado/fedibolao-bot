"""Fronteira de leitura anônima e contrato CSV das três configurações."""
import csv
import json
import subprocess
import unittest
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.error import HTTPError
from urllib.request import urlopen

from fedibolao.leitura import configurar, ler_csv


class Silencioso(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class Publicacao(unittest.TestCase):
    def test_leitura_anonima(self):
        script = """
        const {apurar} = require('./planilhas/FediBolao')
        console.log(JSON.stringify(apurar({
          CONFIG: [['lotofacil-2027','Lotofácil',3.5,'2027-09-07','PENDENTE','privado']],
          PARTICIPANTES: [['@ana@rede.test','Nome Civil','P-1']],
          PAGAMENTOS: [[1,'P-1','pixsecreto',7,true,true,true,'Nome Civil','conta','2027-08-10']],
          APOSTAS: [[123,1,3.5,'reciboprivado']], PREMIACOES: [], REPASSES: []
        }).publico))
        """
        abas = json.loads(subprocess.check_output(["node", "-e", script]))
        pasta = Path(self.enterContext(TemporaryDirectory()))
        for nome, linhas in abas.items():
            with (pasta / (nome + ".csv")).open("w", newline="") as f:
                csv.writer(f).writerows(linhas)
        servidor = ThreadingHTTPServer(("127.0.0.1", 0), partial(Silencioso, directory=pasta))
        self.addCleanup(servidor.server_close)
        Thread(target=servidor.serve_forever, daemon=True).start()
        self.addCleanup(servidor.shutdown)
        url = f"http://127.0.0.1:{servidor.server_port}/"
        for nome in abas:
            with urlopen(url + nome + ".csv") as resposta:
                texto = resposta.read().decode()
            self.assertNotRegex(texto, "Nome Civil|pixsecreto|reciboprivado|privado|conta")
            if nome == "PARTICIPANTES":
                self.assertIn("@ana@rede.test,1,7", texto)
            if nome == "BOT":
                dados = ler_csv(texto, configurar("lotofacil-2027"))
                self.assertEqual((dados["jogos"], dados["arrecadacao"], dados["participantes"]), (2, 7, 1))
        with self.assertRaises(HTTPError) as erro:
            urlopen(url + "PAGAMENTOS.csv")
        self.assertEqual(erro.exception.code, 404)

    def test_contrato_por_edicao(self):
        from datetime import datetime, timedelta, timezone
        from unittest.mock import patch
        for nome in ("lotofacil-2027", "mega-2027", "modelo"):
            c = configurar(nome)
            preco = c["valor_jogo"]
            agora = datetime.now(timezone.utc)
            csv_bot = (f"A,B\nj,2\nr,{preco * 2}\np,1\ne,{nome}\nc,{int(preco*100)}"
                       f"\nd,D-{c['data_limite_apostas']}\nt,")
            dados = ler_csv(csv_bot + agora.isoformat(), c)
            self.assertEqual(dados["jogos"], 2)
            with patch("fedibolao.leitura.alertar") as alerta:
                antigo = ler_csv(csv_bot + (agora - timedelta(days=2)).isoformat(), c)
                alerta.assert_called_once()
                self.assertEqual(dados["assinatura"], antigo["assinatura"])
            for errado in (csv_bot.replace("j,2", "j,1"), csv_bot.replace(nome, "outro"),
                           csv_bot.replace("c,", "c,9"), csv_bot.replace("D-", "X-"), "A,B\nj,2\n"):
                with self.assertRaises(ValueError):
                    ler_csv(errado + agora.isoformat(), c)

    def test_limite_monitoramento(self):
        from fedibolao.campanha import atrasos
        from datetime import timedelta
        c = configurar("mega-2027")
        self.assertEqual(len(atrasos(c, c["abre"], c["abre"] + timedelta(days=20), {})), 4)
