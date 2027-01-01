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
          CONFIG: [['lf','Lotofácil',3.5,'2027-09-07','PENDENTE','privado']],
          PARTICIPANTES: [['@ana@rede.test','Nome Civil','P-1']],
          PAGAMENTOS: [[1,'P-1','pixsecreto',7,true,true,true,'Nome Civil','conta']],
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
                for edicao in ("lotofacil-2027", "mega-2027", "modelo"):
                    c = configurar(edicao)
                    c["valor_jogo"] = type(c["valor_jogo"])("3.50")
                    dados = ler_csv(texto, c)
                    self.assertEqual((dados["jogos"], dados["arrecadacao"], dados["participantes"]), (2, 7, 1))
        with self.assertRaises(HTTPError) as erro:
            urlopen(url + "PAGAMENTOS.csv")
        self.assertEqual(erro.exception.code, 404)
