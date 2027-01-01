import os
import unittest
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zoneinfo import ZoneInfo

import bot


class Campanha(unittest.TestCase):
    def setUp(self):
        pasta = self.enterContext(TemporaryDirectory())
        self.base = Path(pasta)
        for nome in ("config", "modelos"):
            (self.base / nome).symlink_to(bot.BASE / nome)
        self.enterContext(patch.object(bot, "BASE", self.base))
        self.enterContext(patch.dict(os.environ, dict(
            EDICAO="lotofacil-2027", PLANILHA_CSV="csv", PLANILHA_LINK="link",
            CHAVE_PIX="privado", MASTODON_URL="https://teste", MASTODON_TOKEN="fake",
            ENVIAR="sim", ATIVO="sim", GITHUB_EVENT_NAME="schedule"), clear=True))
        self.get = self.enterContext(patch("bot.requests.get"))
        self.post = self.enterContext(patch("bot.requests.post"))
        self.post.return_value.status_code = 200
        self.get.return_value.content = b"A,B\nj,10\nr,35\np,4"

    def rodar(self, dia, hora=10):
        bot.executar(datetime(2027, 8, dia, hora, tzinfo=ZoneInfo("America/Sao_Paulo")))

    def texto(self):
        return self.post.call_args.kwargs["json"]["status"]

    def test_ciclo(self):
        self.rodar(1, 8)
        self.post.assert_not_called()
        self.rodar(1)
        self.assertIn("abertas", self.texto())
        self.rodar(1, 11)
        self.assertEqual(self.post.call_count, 1)
        self.rodar(1, 19)
        self.assertIn("Sem novidades", self.texto())
        self.assertNotIn("Lotofácil", self.texto())
        self.get.return_value.content = b"A,B\nj,12\nr,42\np,5"
        self.rodar(29)
        self.assertIn("mais 2 jogos e agora temos o suficiente para 12 jogos.", self.texto())
        self.assertIn("Falta 1 dia para o encerramento das inscrições.", self.texto())
        self.rodar(30)
        self.assertIn("hoje", self.texto())
        self.rodar(31)
        self.assertIn("R$ 42,00", self.texto())
        self.assertIn("Participantes: 5", self.texto())
        self.assertNotIn("Pix", self.texto())
        self.rodar(31, 19)
        self.assertEqual(self.post.call_count, 5)

    def test_simular(self):
        os.environ.update(ENVIAR="nao", ATIVO="")
        with patch("builtins.print") as p:
            self.rodar(15)
        self.assertNotIn("privado", str(p.call_args))
        self.post.assert_not_called()
        self.assertFalse((self.base / "estados").exists())

    def test_pausa(self):
        os.environ["ATIVO"] = ""
        with self.assertRaises(ValueError):
            self.rodar(1)
        self.post.assert_not_called()

    def test_falha(self):
        self.post.return_value.status_code = 503
        with self.assertRaises(ValueError):
            self.rodar(2)
        self.assertFalse((self.base / "estados").exists())
        self.post.return_value.status_code = 200
        self.rodar(2)
        self.assertEqual(*[c.kwargs["headers"] for c in self.post.call_args_list])

    def test_planilha(self):
        c = bot.configurar("lotofacil-2027")
        for csv in ("", "a,b\nj,-5", "a,b\nj,2\nr,1", "a,b\nj,1.5"):
            with self.assertRaises(ValueError):
                bot.ler_csv(csv, c)
        self.assertEqual(bot.ler_csv("a,b\nj,0", c)["jogos"], 0)
        self.assertEqual(bot.ler_csv("a\n,,,,3", bot.configurar("mega-2027"))["jogos"], 3)

    def test_manual(self):
        os.environ.update(GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_RUN_ID="123")
        self.rodar(2)
        self.rodar(2)
        self.assertEqual(self.post.call_count, 1)
        self.rodar(31)
        self.assertEqual(self.post.call_count, 1)
        os.environ.update(ACAO="encerrar", GITHUB_RUN_ID="124")
        self.rodar(3)
        self.assertNotIn("Pix", self.texto())
        os.environ.update(ACAO="comunicado", GITHUB_RUN_ID="125", COMUNICADO="Jogos registrados")
        self.rodar(4)
        self.assertEqual(self.texto(), "Jogos registrados")
        os.environ.update(EDICAO="mega-2027")
        self.rodar(4)
        self.assertEqual(self.post.call_count, 4)

    def test_antes_da_abertura(self):
        os.environ["EDICAO"] = "mega-2027"
        self.rodar(2)
        self.get.assert_not_called()
        self.post.assert_not_called()

    def test_simulacao_por_padrao(self):
        arquivo = Path(__file__).parent / ".github/workflows/fedibolao.yml"
        workflow = bot.yaml.load(arquivo.read_text(), Loader=bot.yaml.BaseLoader)
        self.assertEqual(workflow["on"]["workflow_dispatch"]["inputs"]["enviar"]["default"], "false")
