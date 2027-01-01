from datetime import date
import unittest

from fedibolao.campanha import janela
from fedibolao.leitura import configurar


class Calendario(unittest.TestCase):
    def test_edicoes(self):
        for nome in ("lotofacil-2027", "mega-2027", "modelo"):
            c = configurar(nome)
            self.assertEqual((c["inicio"], c["encerramento"]),
                             janela(date.fromisoformat(c["data_limite_apostas"])))

    def test_mes_civil(self):
        for limite, inicio, fim in [
            ("2027-09-07", "2027-08-07", "2027-09-03"),
            ("2027-12-31", "2027-11-30", "2027-12-27"),
            ("2028-03-31", "2028-02-29", "2028-03-27"),
            ("2027-01-03", "2026-12-03", "2026-12-30"),
        ]:
            self.assertEqual(janela(date.fromisoformat(limite)),
                             (date.fromisoformat(inicio), date.fromisoformat(fim)))
