#!/usr/bin/env python3
"""Testes offline com fixtures representativas dos formatos reais.

Rodar: python3 -m unittest discover -s tests -v
"""
import json
import sys
import tempfile
import unittest
from unittest import mock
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


class TestSomenteFutebol(unittest.TestCase):
    def evento(self, esporte, titulo="A x B"):
        return A.Evento(esporte=esporte, categoria="Teste", titulo=titulo,
                        inicio=datetime(2026, 12, 12, 14, 0, tzinfo=A.TZ))

    def test_eh_futebol(self):
        for esporte in ("Futebol", "Futebol Feminino", "Futebol de Base"):
            with self.subTest(esporte=esporte):
                self.assertTrue(A.eh_futebol(self.evento(esporte)))
        for esporte in ("Futsal", "Futebol Americano", "Futevôlei",
                        "Basquete", "Vôlei", "Hóquei", "Lutas", "Motor"):
            with self.subTest(esporte=esporte):
                self.assertFalse(A.eh_futebol(self.evento(esporte)))

    def test_filtro_nas_fixtures(self):
        eventos, _ = A.coletar_fixtures(FIXTURES, DIA)
        todos = A.deduplicar(eventos)
        self.assertTrue(any(e.esporte != "Futebol" for e in todos))
        so_futebol = A.filtrar_futebol(todos)
        self.assertTrue(so_futebol)
        self.assertTrue(all(e.esporte == "Futebol" for e in so_futebol))
        # feminino permanece (vem como esporte Futebol nas fontes)
        feminino = self.evento("Futebol", "Ferroviária x RB Bragantino")
        feminino.categoria = "Paulistão Feminino"
        self.assertIn(feminino, A.filtrar_futebol(todos + [feminino]))
        self.assertTrue(any("Palmeiras" in e.titulo for e in so_futebol))
        self.assertFalse(any(e.esporte in ("Basquete", "Vôlei", "Futsal")
                             for e in so_futebol))

    def rodar_main(self, extra):
        with tempfile.TemporaryDirectory() as tmp:
            codigo = A.main(["--fixture", str(FIXTURES), "--data", "2026-12-12",
                             "--saida", tmp] + extra)
            self.assertEqual(codigo, 0)
            dados = json.loads(
                (Path(tmp) / "data" / "jogos.json").read_text(encoding="utf-8"))
            hoje = json.loads(
                (Path(tmp) / "data" / "jogos-hoje.json").read_text(encoding="utf-8"))
            readme = (Path(tmp) / "README.md").read_text(encoding="utf-8")
            return dados, hoje, readme

    def test_padrao_somente_futebol(self):
        dados, hoje, readme = self.rodar_main([])
        self.assertEqual(dados["escopo"], "futebol")
        for payload in (dados, hoje):
            self.assertTrue(payload["jogos"])
            self.assertTrue(all(j["esporte"] == "Futebol"
                                for j in payload["jogos"]))
        self.assertIn("jogos de futebol hoje", readme)
        self.assertNotIn("Basquete", readme)

    def test_todos_esportes_volta(self):
        dados, _, _ = self.rodar_main(["--todos-esportes"])
        self.assertEqual(dados["escopo"], "todos_os_esportes")
        self.assertTrue(any(j["esporte"] != "Futebol" for j in dados["jogos"]))



class TestUmDia(unittest.TestCase):
    def test_resolver_dias(self):
        # produto de 1 dia: --dias 7 sozinho não amplia a janela
        self.assertEqual(A.resolver_dias(None, False), 1)
        self.assertEqual(A.resolver_dias(7, False), 1)
        self.assertEqual(A.resolver_dias(1, False), 1)
        # voltar a vários dias exige a opção consciente
        self.assertEqual(A.resolver_dias(7, True), 7)
        self.assertEqual(A.resolver_dias(None, True), 7)
        self.assertEqual(A.resolver_dias(3, True), 3)

    def rodar_main(self, extra, eventos=None):
        with tempfile.TemporaryDirectory() as tmp:
            if eventos is None:
                codigo = A.main(["--fixture", str(FIXTURES),
                                 "--data", "2026-12-12", "--saida", tmp] + extra)
            else:
                with mock.patch.object(
                        A, "coletar_fixtures",
                        return_value=(eventos, [{"nome": "Teste", "url": "u",
                                                 "eventos": len(eventos),
                                                 "erro": None}])):
                    codigo = A.main(["--fixture", str(FIXTURES),
                                     "--data", "2026-12-12",
                                     "--saida", tmp] + extra)
            self.assertEqual(codigo, 0)
            dados = json.loads(
                (Path(tmp) / "data" / "jogos.json").read_text(encoding="utf-8"))
            hoje = json.loads(
                (Path(tmp) / "data" / "jogos-hoje.json").read_text(encoding="utf-8"))
            return dados, hoje

    def test_dias7_sem_varios_dias_so_hoje(self):
        dados, hoje = self.rodar_main(["--dias", "7"])
        for payload in (dados, hoje):
            self.assertEqual(payload["dias"], 1)
            self.assertEqual(payload["escopo"], "futebol")
            self.assertTrue(payload["jogos"])
            self.assertTrue(all(j["data"] == "2026-12-12"
                                for j in payload["jogos"]))
            self.assertTrue(all(j["esporte"] == "Futebol"
                                for j in payload["jogos"]))
        self.assertEqual(dados["jogos"], hoje["jogos"])

    def test_amanha_e_outro_esporte_excluidos(self):
        def ev(esporte, titulo, dia):
            return A.Evento(esporte=esporte, categoria="Teste", titulo=titulo,
                            inicio=datetime(2026, 12, dia, 14, 0, tzinfo=A.TZ),
                            fontes=[{"nome": "Teste", "url": "u"}])
        eventos = [ev("Futebol", "Hoje FC x Rival", 12),
                   ev("Futebol", "Amanhã FC x Rival", 13),
                   ev("Futebol", "Depois FC x Rival", 18),
                   ev("Basquete", "Basquete x Hoje", 12)]
        dados, hoje = self.rodar_main(["--dias", "7"], eventos)
        for payload in (dados, hoje):
            self.assertEqual([j["titulo"] for j in payload["jogos"]],
                             ["Hoje FC x Rival"])
            self.assertTrue(all(j["data"] == "2026-12-12"
                                for j in payload["jogos"]))

    def test_varios_dias_volta(self):
        def ev(titulo, dia):
            return A.Evento(esporte="Futebol", categoria="Teste", titulo=titulo,
                            inicio=datetime(2026, 12, dia, 14, 0, tzinfo=A.TZ),
                            fontes=[{"nome": "Teste", "url": "u"}])
        eventos = [ev("Hoje FC x Rival", 12), ev("Amanhã FC x Rival", 13)]
        dados, hoje = self.rodar_main(["--varios-dias", "--dias", "7"], eventos)
        self.assertEqual(dados["dias"], 7)
        self.assertEqual({j["data"] for j in dados["jogos"]},
                         {"2026-12-12", "2026-12-13"})
        self.assertEqual([j["titulo"] for j in hoje["jogos"]],
                         ["Hoje FC x Rival"])


if __name__ == "__main__":
    unittest.main()
