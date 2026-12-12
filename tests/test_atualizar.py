#!/usr/bin/env python3
"""Testes offline com fixtures representativas dos formatos reais.

Rodar: python3 -m unittest discover -s tests -v
"""
import sys
import unittest
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import atualizar as A  # noqa: E402

FIXTURES = Path(__file__).resolve().parent / "fixtures"
DIA = date(2026, 12, 12)


def ler(nome):
    return (FIXTURES / nome).read_text(encoding="utf-8")


class TestCanais(unittest.TestCase):
    def test_variacoes(self):
        casos = {
            "SporTV": "sportv", "sportv": "sportv", "Sportv 2": "sportv2",
            "sportv2": "sportv2", "TV Globo": "globo", "Globo (RS)": "globo",
            "ge tv": "ge-tv", "GETV": "ge-tv", "ESPN 4": "espn4",
            "ESPN4": "espn4", "Disney+ Premium": "disney-plus",
            "CazéTV": "cazetv", "BandSports": "bandsports",
            "Premiere": "premiere", "YouTube da ESPN Brasil": "youtube-espn",
            "YouTube da SportyNet": "youtube-sportynet",
            "YouTube (Aleagues)": "youtube-aleagues",
            "FIBA (YouTube)": "youtube-fiba",
        }
        for bruto, chave in casos.items():
            with self.subTest(bruto=bruto):
                self.assertEqual(A.normalizar_canal(bruto).chave, chave)

    def test_tipos(self):
        self.assertEqual(A.normalizar_canal("Globo").tipo, "tv_aberta")
        self.assertEqual(A.normalizar_canal("ESPN").tipo, "tv_fechada")
        self.assertEqual(A.normalizar_canal("Disney+").tipo, "streaming")
        self.assertEqual(A.normalizar_canal("CazéTV").tipo, "youtube")

    def test_dividir(self):
        canais = A.dividir_canais("Globo, sportv, Globoplay, GE TV e CazéTV")
        self.assertEqual([c.chave for c in canais],
                         ["globo", "sportv", "globoplay", "ge-tv", "cazetv"])
        canais = A.dividir_canais("SportyNet (TV e YouTube) e XSports (em andamento)")
        self.assertEqual([c.chave for c in canais],
                         ["sportynet", "youtube-sportynet", "xsports"])
        self.assertEqual(A.dividir_canais(""), [])
        self.assertEqual(A.dividir_canais("Transmissão a confirmar"), [])


class TestParsers(unittest.TestCase):
    def test_ondeassistir(self):
        eventos = A.parse_ondeassistir(ler("ondeassistir.html"), DIA, "u")
        self.assertEqual(len(eventos), 4)
        palmeiras = next(e for e in eventos if "Palmeiras" in e.titulo)
        self.assertEqual(palmeiras.inicio.isoformat(), "2026-12-12T14:00:00-03:00")
        self.assertEqual({c.chave for c in palmeiras.canais},
                         {"cazetv", "ge-tv", "globo", "sportv"})
        sem_canal = next(e for e in eventos if "Gil Vicente" in e.titulo)
        self.assertEqual(sem_canal.canais, [])
        nba = next(e for e in eventos if e.esporte == "Basquete")
        self.assertEqual(nba.categoria, "NBA")

    def test_antenados(self):
        eventos = A.parse_antenados(ler("antenados.html"), DIA, "u")
        self.assertEqual(len(eventos), 5)
        canberra = next(e for e in eventos if "Canberra" in e.titulo)
        self.assertEqual({c.chave for c in canberra.canais}, {"youtube-a-leagues"})
        volei = next(e for e in eventos if e.esporte == "Vôlei")
        self.assertEqual({c.chave for c in volei.canais}, {"ge-tv", "sportv2"})

    def test_auvaro(self):
        eventos = A.parse_auvaro_conteudo(ler("auvaro.html"), DIA, "u")
        self.assertEqual(len(eventos), 3)
        futsal = next(e for e in eventos if e.esporte == "Futsal")
        self.assertIn("xsports", {c.chave for c in futsal.canais})
        dortmund = next(e for e in eventos if "Dortmund" in e.titulo)
        self.assertEqual({c.chave for c in dortmund.canais},
                         {"sportynet", "youtube-sportynet", "xsports"})

    def test_oddsfutebol(self):
        eventos = A.parse_oddsfutebol(ler("oddsfutebol.html"), "u")
        self.assertEqual(len(eventos), 3)
        koln = next(e for e in eventos if "Köln" in e.titulo)
        self.assertEqual({c.chave for c in koln.canais}, {"sportv", "globoplay"})
        sem_tv = next(e for e in eventos if "Gil Vicente" in e.titulo)
        self.assertEqual(sem_tv.canais, [])


class TestDedupeStatus(unittest.TestCase):
    def setUp(self):
        eventos, _ = A.coletar_fixtures(FIXTURES, DIA)
        self.eventos = A.deduplicar(eventos)

    def test_dedupe_uniao_canais(self):
        fulham = [e for e in self.eventos if "Fulham" in e.titulo]
        self.assertEqual(len(fulham), 1)
        self.assertEqual({c.chave for c in fulham[0].canais},
                         {"espn4", "disney-plus"})
        self.assertGreaterEqual(len({f["nome"] for f in fulham[0].fontes}), 2)

    def test_alias_time(self):
        # "Colônia x RB Leipzig" (Auvaro) == "1. FC Köln x RB Leipzig" (Odds)
        leipzig = [e for e in self.eventos if "Leipzig" in e.titulo]
        self.assertEqual(len(leipzig), 1)
        self.assertIn("sportv", {c.chave for c in leipzig[0].canais})

    def test_sem_canal_a_confirmar(self):
        gil = next(e for e in self.eventos if "Gil Vicente" in e.titulo)
        d = gil.to_dict(datetime(2026, 12, 12, 10, 0, tzinfo=A.TZ))
        self.assertEqual(d["transmissao"], "a_confirmar")
        self.assertEqual(d["confianca"], "baixa")
        self.assertIsNone(d["santstv"]["canal_principal_chave"])

    def test_status_e_fuso(self):
        palmeiras = next(e for e in self.eventos if "Palmeiras" in e.titulo)
        self.assertEqual(palmeiras.status(
            datetime(2026, 12, 12, 13, 0, tzinfo=A.TZ)), "agendado")
        self.assertEqual(palmeiras.status(
            datetime(2026, 12, 12, 15, 0, tzinfo=A.TZ)), "ao_vivo")
        self.assertEqual(palmeiras.status(
            datetime(2026, 12, 12, 20, 0, tzinfo=A.TZ)), "encerrado")
        d = palmeiras.to_dict(datetime(2026, 12, 12, 13, 0, tzinfo=A.TZ))
        self.assertTrue(d["inicio_iso"].endswith("-03:00"))
        self.assertEqual(d["mandante"], "Palmeiras")
        self.assertEqual(d["santstv"]["canal_principal_chave"], "globo")
        self.assertEqual(d["confianca"], "alta")


if __name__ == "__main__":
    unittest.main()
