import os
import unittest
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zoneinfo import ZoneInfo

import json
import shutil
from datetime import timedelta

import requests
import yaml

from fedibolao import app as bot
from fedibolao import estado, leitura, textos


class Campanha(unittest.TestCase):
    def setUp(self):
        pasta = self.enterContext(TemporaryDirectory())
        self.base = Path(pasta)
        shutil.copytree(bot.BASE / "config", self.base / "config")
        shutil.copytree(Path(__file__).parent / "fixtures", self.base / "config", dirs_exist_ok=True)
        (self.base / "modelos").symlink_to(bot.BASE / "modelos")
        for modulo in (bot, estado, leitura, textos):
            self.enterContext(patch.object(modulo, "BASE", self.base))
        self.enterContext(patch.dict(os.environ, dict(
            EDICAO="lotofacil-2027", PLANILHA_CSV="csv", PLANILHA_LINK="link",
            CHAVE_PIX="privado", MASTODON_URL="https://teste", MASTODON_TOKEN="fake",
            ENVIAR="sim", ATIVO="sim", GITHUB_EVENT_NAME="schedule"), clear=True))
        self.get = self.enterContext(patch("requests.get"))
        self.post = self.enterContext(patch("requests.post"))
        self.post.return_value.status_code = 200
        self.post.return_value.json.return_value = {"url": "https://teste/posts/123"}
        bot.salvar(self.base / "agenda.json", dict(edicao="lotofacil-2027", desde="2027-07-30T00:00:00-03:00"))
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
        os.environ.update(ENVIAR="nao", ATIVO="", GITHUB_EVENT_NAME="workflow_dispatch")
        with patch("builtins.print") as p:
            self.rodar(15)
        self.assertNotIn("privado", str(p.call_args))
        self.post.assert_not_called()
        self.assertFalse((self.base / "estados").exists())

    def test_pausa(self):
        os.environ.update(ATIVO="", GITHUB_EVENT_NAME="workflow_dispatch")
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
                leitura.ler_csv(csv, c)
        self.assertEqual(leitura.ler_csv("a,b\nj,0", c)["jogos"], 0)
        self.assertEqual(leitura.ler_csv("a\n,,,,3", {"celulas": {"jogos": "E2"}})["jogos"], 3)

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
        os.environ.update(EDICAO="mega-2027", GITHUB_EVENT_NAME="workflow_dispatch")
        self.rodar(2)
        self.get.assert_not_called()
        self.post.assert_not_called()

    def test_simulacao_por_padrao(self):
        arquivo = Path(__file__).resolve().parents[1] / ".github/workflows/fedibolao.yml"
        workflow = yaml.load(arquivo.read_text(), Loader=yaml.BaseLoader)
        self.assertEqual(workflow["on"]["workflow_dispatch"]["inputs"]["enviar"]["default"], "false")

    def test_controle(self):
        os.environ.update(GITHUB_EVENT_NAME="workflow_dispatch", ACAO="pausar", ENVIAR="nao")
        self.rodar(1)
        self.assertEqual(json.loads((self.base / "agenda.json").read_text()), {})
        os.environ.update(GITHUB_EVENT_NAME="schedule", ENVIAR="sim")
        self.rodar(3)
        self.get.assert_not_called()
        self.assertFalse((self.base / "alertas.txt").exists())
        os.environ.update(GITHUB_EVENT_NAME="workflow_dispatch", ACAO="ativar")
        self.get.return_value.json.return_value = {"id": "1"}
        self.get.return_value.status_code = 200
        self.rodar(3)
        os.environ.update(ACAO="status")
        with patch("builtins.print") as saida:
            self.rodar(3)
        self.assertIn("lotofacil-2027", str(saida.call_args))
        self.post.assert_not_called()
        os.environ.update(GITHUB_EVENT_NAME="schedule")
        self.rodar(3, 19)
        self.post.assert_called_once()
        self.assertFalse((self.base / "alertas.txt").exists())

    def test_artefato(self):
        os.environ.clear()
        os.environ.update(EDICAO="modelo", ACAO="simular-campanha")
        self.rodar(1)
        txt = (self.base / "simulacao.txt").read_text(encoding="utf-8")
        frases = ["Inscrições abertas", "mais 15 jogos", "Sem novidades", "Faltam 3 dias",
                  "Falta 1 dia", "terminam hoje", "Inscrições encerradas"]
        pos = [txt.index(f) for f in frases]
        self.assertEqual(pos, sorted(pos))
        self.assertEqual(txt.count("CW: "), 10)
        self.assertFalse((self.base / "estados").exists())
        self.get.assert_not_called()
        self.post.assert_not_called()

    def test_validacao(self):
        os.environ.update(GITHUB_EVENT_NAME="workflow_dispatch", ACAO="validar")
        for campo, valor in [("nome", None), ("inicio", "2028-02-01"),
                             ("horarios", ["24:00"]), ("hora_inicio", "1:30"),
                             ("celulas", {"jogos": "1B"})]:
            c = yaml.safe_load((self.base / "config/modelo.yaml").read_text())
            c[campo] = valor
            with patch("yaml.safe_load", return_value=c), self.assertRaises(ValueError):
                self.rodar(1)
        self.get.assert_not_called()
        self.post.assert_not_called()

    def test_conexoes_independentes(self):
        os.environ.update(GITHUB_EVENT_NAME="workflow_dispatch", ACAO="conexoes")
        r = self.get.return_value
        r.json.return_value = {"id": "2"}
        r.status_code = 200
        self.get.side_effect = [requests.Timeout("privado"), r]
        with patch("builtins.print") as saida, self.assertRaises(ValueError):
            self.rodar(1)
        self.assertIn("falhou", str(saida.call_args_list))
        self.assertIn("OK", str(saida.call_args_list))
        self.assertNotIn("privado", str(saida.call_args_list))
        self.assertIn("verify_credentials", self.get.call_args.args[0])
        self.post.assert_not_called()

    def test_limites(self):
        os.environ.update(GITHUB_EVENT_NAME="workflow_dispatch", EDICAO="modelo", ENVIAR="nao")
        for data, resultado in [("01T08:59", "ainda"), ("01T09:00", "abertas"),
                                ("01T09:01", "abertas"), ("30T18:59", "hoje"),
                                ("30T19:00", "encerradas"), ("30T19:01", "encerradas")]:
            os.environ["DATA_TESTE"] = "2027-08-" + data
            self.get.return_value.content = b"A,B\nj,7\nr,35\np,4"
            with patch("builtins.print") as saida:
                self.rodar(1)
            self.assertIn(resultado, str(saida.call_args))

    def test_historico_e_queda(self):
        self.rodar(1)
        self.rodar(1)
        self.get.return_value.content = b"A,B\nj,9\nr,32\np,4"
        self.rodar(1, 19)
        alerta = (self.base / "alertas.txt").read_text()
        self.assertIn("jogos, arrecadacao", alerta)
        estado = json.loads((self.base / "estados/lotofacil-2027.json").read_text())
        self.assertEqual(len(estado["historico"]), 2)
        item = estado["historico"][0]
        self.assertEqual(item["url"], "https://teste/posts/123")
        self.assertEqual(item["fuso"], "America/Sao_Paulo")
        self.assertIsNotNone(datetime.fromisoformat(item["data"]).tzinfo)

    def test_monitor(self):
        c = bot.configurar("modelo")
        inicio = c["abre"]
        limite = inicio + timedelta(minutes=83)
        self.assertFalse(bot.atrasos(c, inicio, limite - timedelta(seconds=1), {}))
        faltas = bot.atrasos(c, inicio, limite, {})
        self.assertEqual(faltas, ["2027-08-01-09:23:00"])
        self.assertFalse(bot.atrasos(c, inicio, limite, {"eventos": faltas}))
        self.assertFalse(bot.atrasos(c, inicio, c["fecha"], {}))
        self.assertFalse(bot.atrasos(c, inicio, limite, {"encerrado": True}))

    def test_queda_incompativel(self):
        self.rodar(1)
        self.get.return_value.content = b"A,B\nj,10\nr,31\np,4"
        with self.assertRaisesRegex(ValueError, "insuficiente"):
            self.rodar(1, 19)
        self.assertIn("arrecadacao", (self.base / "alertas.txt").read_text())
        self.post.assert_called_once()

    def test_agenda_ausente(self):
        (self.base / "agenda.json").unlink()
        self.rodar(1)
        self.get.assert_not_called()
        self.post.assert_not_called()

    def test_timeout_sem_estado(self):
        self.post.side_effect = requests.Timeout("rede")
        with self.assertRaises(requests.Timeout):
            self.rodar(1)
        self.assertFalse((self.base / "estados").exists())
        chave = self.post.call_args.kwargs["headers"]["Idempotency-Key"]
        self.post.side_effect = None
        self.rodar(1)
        self.assertEqual(chave, self.post.call_args.kwargs["headers"]["Idempotency-Key"])

    def test_sem_credenciais_na_simulacao(self):
        os.environ.update(GITHUB_EVENT_NAME="workflow_dispatch", ACAO="simular-campanha")
        self.rodar(1)
        texto = (self.base / "simulacao.txt").read_text()
        for campo in ("MASTODON_TOKEN", "CHAVE_PIX", "PLANILHA_LINK"):
            self.assertNotIn(os.environ[campo], texto)
        self.post.assert_not_called()

    def test_rejeitar_url_com_segredo(self):
        self.post.return_value.json.return_value = {"url": "https://teste/p?token=fake"}
        with self.assertRaisesRegex(ValueError, "URL inesperada"):
            self.rodar(1)
        self.assertFalse((self.base / "estados").exists())

    def test_recuperar_sem_repostar(self):
        import subprocess

        def git(*args):
            return subprocess.check_output(["git", *args], cwd=self.base)

        git("init", "-q")
        self.rodar(1)
        git("add", "estados")
        copia = git("diff", "--cached", "--binary")
        self.assertNotIn(b"privado", copia)
        self.assertNotIn(b"fake", copia)
        # Outro checkout com o estado anterior ao push.
        (self.base / "controle.patch").write_bytes(copia)
        git("rm", "-q", "-f", "--", "estados/lotofacil-2027.json")
        args = ("--index", "--include=estados/*.json", "controle.patch")
        git("apply", "--check", *args)
        git("apply", *args)
        self.rodar(1)
        self.post.assert_called_once()
        self.assertIn(b"https://teste/posts/123", git("diff", "--cached"))
