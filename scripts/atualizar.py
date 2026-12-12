#!/usr/bin/env python3
"""Sants Jogos do Dia — coleta agenda de futebol pública brasileira.

Busca, em fontes públicas e sem login, os jogos de futebol de apenas
1 dia — o dia atual em America/Sao_Paulo — com data, horário e canais de
transmissão, deduplica entre fontes e gera:

  data/jogos.json       — só o dia atual (mesmo conteúdo de jogos)
  data/jogos-hoje.json  — só o dia atual
  README.md             — tabela do dia entre marcadores JOGOS:INICIO/FIM

Fontes (todas públicas, baixa frequência, com atribuição no JSON):
  1. OndeAssistir (ondeassistir.net.br) — agenda de todos os esportes,
     URL determinística por dia: /?oa_dia=AAAA-MM-DD.
  2. Antenados na TV e Streaming — agenda diária de todos os esportes,
     URL determinística por data.
  3. Auvaro Maia — agenda esportiva diária (descoberta via WP REST).
  4. OddsFutebol — futebol do dia (confirmação independente).

Só dados factuais (jogo, data, hora, competição, canal). Nenhum texto de
artigo é copiado. Canal sem confirmação em nenhuma fonte fica como
"a confirmar" — nunca é inventado.

O produto é somente futebol (inclui feminino e base; exclui futsal,
futebol americano e os demais esportes) e apenas 1 dia: o dia atual.
--dias N sozinho NÃO amplia a janela (é ignorado com aviso, para o
workflow antigo com --dias 7 não publicar vários dias); voltar a vários
dias exige a opção consciente --varios-dias --dias N. Com
--todos-esportes, volta a publicar todos os esportes que as fontes cobrem.

Uso:
  python3 scripts/atualizar.py                 # coleta real, futebol de hoje
  python3 scripts/atualizar.py --todos-esportes  # todos os esportes, hoje
  python3 scripts/atualizar.py --varios-dias --dias 7
                                               # volta a hoje + 6 dias
  python3 scripts/atualizar.py --fixture tests/fixtures --data 2026-12-12
                                               # offline, a partir de fixtures
Somente biblioteca padrão do Python 3.10+.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from dataclasses import dataclass, field
from datetime import date, datetime, time as dtime, timedelta
from html.parser import HTMLParser
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Sao_Paulo")
ROOT = Path(__file__).resolve().parent.parent
# Escopo do produto: apenas 1 dia (o dia atual em America/Sao_Paulo).
DIAS_PRODUTO = 1


def resolver_dias(dias_pedido: int | None, varios_dias: bool) -> int:
    """Dias da janela de coleta.

    Por padrão, 1 dia — mesmo se --dias 7 for passado (ex.: workflow
    antigo ainda não corrigido). Ampliar a janela exige a opção
    consciente --varios-dias junto de --dias N.
    """
    if varios_dias:
        return max(1, dias_pedido or 7)
    return DIAS_PRODUTO
USER_AGENT = (
    "SantsJogosDoDia/1.0 (+https://github.com/sants2tech/sants-jogos-do-dia; "
    "agenda esportiva publica, 1 coleta/hora)"
)
log = logging.getLogger("jogos")

# --------------------------------------------------------------------------
# Utilidades de texto
# --------------------------------------------------------------------------

def sem_acento(texto: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c)
    )


def norm(texto: str) -> str:
    """Normaliza para comparação: minúsculas, sem acento, só [a-z0-9 ]."""
    texto = sem_acento(texto or "").lower()
    texto = re.sub(r"[^a-z0-9]+", " ", texto)
    return re.sub(r"\s+", " ", texto).strip()


def slug(texto: str) -> str:
    return norm(texto).replace(" ", "-") or "evento"


# --------------------------------------------------------------------------
# Canais: normalização, tipo e chave para o SantsTV
# --------------------------------------------------------------------------
# chave -> (nome de exibição, tipo)
CANAIS_CONHECIDOS: dict[str, tuple[str, str]] = {
    "globo": ("Globo", "tv_aberta"),
    "band": ("Band", "tv_aberta"),
    "record": ("Record", "tv_aberta"),
    "record-news": ("Record News", "tv_aberta"),
    "sbt": ("SBT", "tv_aberta"),
    "tv-brasil": ("TV Brasil", "tv_aberta"),
    "redetv": ("RedeTV!", "tv_aberta"),
    "xsports": ("XSports", "tv_fechada"),
    "sportynet": ("SportyNet", "tv_fechada"),
    "sportv": ("sportv", "tv_fechada"),
    "sportv2": ("sportv2", "tv_fechada"),
    "sportv3": ("sportv3", "tv_fechada"),
    "sportv4": ("sportv4", "tv_fechada"),
    "espn": ("ESPN", "tv_fechada"),
    "espn2": ("ESPN 2", "tv_fechada"),
    "espn3": ("ESPN 3", "tv_fechada"),
    "espn4": ("ESPN 4", "tv_fechada"),
    "espn5": ("ESPN 5", "tv_fechada"),
    "espn6": ("ESPN 6", "tv_fechada"),
    "premiere": ("Premiere", "tv_fechada"),
    "bandsports": ("BandSports", "tv_fechada"),
    "combate": ("Combate", "tv_fechada"),
    "tnt": ("TNT", "tv_fechada"),
    "tnt-sports": ("TNT Sports", "tv_fechada"),
    "space": ("Space", "tv_fechada"),
    "nsports": ("NSports", "tv_fechada"),
    "canal-goat": ("Canal GOAT", "youtube"),
    "cazetv": ("CazéTV", "youtube"),
    "ge-tv": ("ge tv", "youtube"),
    "globoplay": ("Globoplay", "streaming"),
    "disney-plus": ("Disney+", "streaming"),
    "dazn": ("DAZN", "streaming"),
    "prime-video": ("Prime Video", "streaming"),
    "hbo-max": ("HBO Max", "streaming"),
    "paramount-plus": ("Paramount+", "streaming"),
    "apple-tv": ("Apple TV", "streaming"),
    "onefootball": ("OneFootball", "streaming"),
    "pluto-tv": ("Pluto TV", "streaming"),
    "fifa-plus": ("FIFA+", "streaming"),
    "nba-league-pass": ("NBA League Pass", "streaming"),
    "nfl-game-pass": ("NFL Game Pass", "streaming"),
    "vbtv": ("VBTV", "streaming"),
    "bandplay": ("BandPlay", "streaming"),
    "esporte-na-band": ("Esporte na Band", "youtube"),
    "canal-gol-brasil": ("Canal GOL Brasil", "youtube"),
    "romario-tv": ("Romário TV", "youtube"),
    "jovem-pan-esportes": ("Jovem Pan Esportes", "youtube"),
    "lance": ("Lance!", "youtube"),
    "canal-volei-brasil": ("Canal Vôlei Brasil", "youtube"),
    "canal-zico-10": ("Canal Zico 10", "youtube"),
    "youtube-fiba": ("YouTube FIBA", "youtube"),
    "terra-brasil": ("Terra Brasil", "streaming"),
}

# apelido normalizado -> chave
APELIDOS_CANAL: dict[str, str] = {
    "tv globo": "globo", "rede globo": "globo", "globo tv": "globo",
    "sportv 1": "sportv", "sportv 2": "sportv2", "sportv 3": "sportv3",
    "sportv 4": "sportv4", "spor tv": "sportv",
    "espn 1": "espn", "espn brasil": "espn",
    "premiere fc": "premiere", "premiere clubes": "premiere",
    "band sports": "bandsports",
    "ge tv": "ge-tv", "getv": "ge-tv", "ge": "ge-tv",
    "caze tv": "cazetv", "cazetv": "cazetv",
    "disney": "disney-plus", "disney plus": "disney-plus",
    "disney premium": "disney-plus",
    "amazon prime video": "prime-video", "prime": "prime-video",
    "max": "hbo-max", "hbo": "hbo-max",
    "paramount": "paramount-plus",
    "apple tv plus": "apple-tv",
    "goat": "canal-goat",
    "canal gol br": "canal-gol-brasil", "gol brasil": "canal-gol-brasil",
    "x sports": "xsports",
    "sporty net": "sportynet",
    "rede tv": "redetv",
    "fifa": "fifa-plus",
    "nba game pass": "nba-league-pass",
    "disney premiumf": "disney-plus",
    "cana1 zico 10": "canal-zico-10",
    "fiba": "youtube-fiba",
    "terra": "terra-brasil",
}


@dataclass
class Canal:
    nome: str
    chave: str
    tipo: str

    def to_dict(self) -> dict:
        return {"nome": self.nome, "chave": self.chave, "tipo": self.tipo}


def normalizar_canal(bruto: str) -> Canal | None:
    """Transforma o nome como veio da fonte em Canal normalizado (ou None)."""
    nome = re.sub(r"\s+", " ", (bruto or "")).strip(" .;,-–—")
    if not nome:
        return None
    # "YouTube (Aleagues)" -> canal de YouTube
    m_yt2 = re.match(r"^youtube\s*\((.+)\)$", nome, flags=re.I)
    if m_yt2:
        base = m_yt2.group(1).strip()
        return Canal(f"YouTube {base}", f"youtube-{slug(base)}", "youtube")
    # "FIBA (YouTube)" / "93 Sports (YouTube)" -> canal de YouTube
    m_yt = re.match(r"^(.+?)\s*\(youtube\)$", nome, flags=re.I)
    if m_yt:
        base = re.sub(r"\([^)]*\)", "", m_yt.group(1)).strip()
        chave_base = APELIDOS_CANAL.get(norm(base), slug(base))
        if chave_base.startswith("youtube-"):
            chave_base = chave_base[len("youtube-"):]
        return Canal(f"YouTube {base}", f"youtube-{chave_base}", "youtube")
    # remove observações entre parênteses e sufixos editoriais
    nome_limpo = re.sub(r"\([^)]*\)", "", nome).strip(" .;,-–—")
    nome_limpo = re.sub(
        r"\s+(após|depois|em andamento|ao vivo|grátis|gratis)\b.*$",
        "", nome_limpo, flags=re.I,
    ).strip(" .;,-–—")
    if not nome_limpo:
        return None
    n = norm(nome_limpo)

    # "YouTube da ESPN Brasil" / "YouTube (FIBA)" / "ESPN Brasil (YouTube)"
    m = re.match(r"^youtube (?:da|do|de|dos|das)? ?(.+)$", n)
    if m and m.group(1):
        base = m.group(1).strip()
        chave_base = APELIDOS_CANAL.get(base, slug(base))
        exibicao = CANAIS_CONHECIDOS.get(chave_base, (nome_limpo, ""))[0]
        exibicao = re.sub(r"^youtube (da|do|de|dos|das)\s+", "", nome_limpo, flags=re.I)
        return Canal(f"YouTube {exibicao}", f"youtube-{chave_base}", "youtube")
    if n.endswith(" youtube"):
        base = n[: -len(" youtube")].strip()
        chave_base = APELIDOS_CANAL.get(base, slug(base))
        return Canal(f"YouTube {nome_limpo[:-8].strip()}", f"youtube-{chave_base}", "youtube")

    chave = APELIDOS_CANAL.get(n)
    if chave is None:
        # sportv2 / espn4 colados ou separados
        m = re.match(r"^(sportv|espn)\s*([1-6])$", n)
        if m:
            chave = m.group(1) if m.group(2) == "1" else f"{m.group(1)}{m.group(2)}"
    if chave is None and n.replace(" ", "-") in CANAIS_CONHECIDOS:
        chave = n.replace(" ", "-")
    if chave is None and n.replace(" ", "") in CANAIS_CONHECIDOS:
        chave = n.replace(" ", "")
    if chave and chave in CANAIS_CONHECIDOS:
        exibicao, tipo = CANAIS_CONHECIDOS[chave]
        return Canal(exibicao, chave, tipo)
    # canal desconhecido: mantém o nome da fonte, chave por slug
    tipo = "streaming" if re.search(r"\b(tv|play|plus|streaming)\b", n) and "tv" not in n.split()[-1:] else "outro"
    if "youtube" in n:
        tipo = "youtube"
    return Canal(nome_limpo, slug(nome_limpo), tipo)


def dividir_canais(texto: str) -> list[Canal]:
    """Divide 'Globo, sportv, GE TV e CazéTV' em canais normalizados."""
    if not texto:
        return []
    texto = re.sub(r"\s+", " ", texto).strip()
    texto = re.sub(r"\(em andamento\)", "", texto, flags=re.I)
    # "SportyNet (TV e YouTube)" -> "SportyNet, YouTube da SportyNet"
    texto = re.sub(
        r"([\wÀ-ÿ+ ]+?)\s*\(TV e YouTube\)",
        lambda m: f"{m.group(1).strip()}, YouTube da {m.group(1).strip()}",
        texto, flags=re.I,
    )
    partes = re.split(r"\s*[,;·]\s*|\s+e\s+", texto)
    canais: list[Canal] = []
    vistos: set[str] = set()
    for parte in partes:
        parte = parte.strip(" .")
        if not parte or norm(parte) in {"a confirmar", "transmissao a confirmar", "sem transmissao"}:
            continue
        canal = normalizar_canal(parte)
        if canal and canal.chave not in vistos:
            vistos.add(canal.chave)
            canais.append(canal)
    return canais


# --------------------------------------------------------------------------
# DOM mínimo (html.parser) — suficiente para as fontes, sem dependências
# --------------------------------------------------------------------------

BLOCOS = {"p", "div", "li", "h1", "h2", "h3", "h4", "h5", "tr", "article",
          "section", "br", "ul", "ol", "table", "header", "footer"}
IGNORAR = {"script", "style", "noscript", "svg", "iframe", "form", "button"}


@dataclass
class No:
    tag: str
    attrs: dict
    filhos: list = field(default_factory=list)  # No | str

    def classes(self) -> set[str]:
        return set((self.attrs.get("class") or "").split())

    def texto(self) -> str:
        partes: list[str] = []
        for f in self.filhos:
            if isinstance(f, str):
                partes.append(f)
            elif f.tag in IGNORAR:
                continue
            elif f.tag in BLOCOS:
                partes.append("\n" + f.texto() + "\n")
            else:
                partes.append(f.texto())
        return "".join(partes)

    def buscar(self, pred) -> list["No"]:
        achados = []
        if pred(self):
            achados.append(self)
        for f in self.filhos:
            if isinstance(f, No):
                achados.extend(f.buscar(pred))
        return achados

    def primeiro(self, pred) -> "No | None":
        if pred(self):
            return self
        for f in self.filhos:
            if isinstance(f, No):
                r = f.primeiro(pred)
                if r is not None:
                    return r
        return None


class _Parser(HTMLParser):
    VOID = {"br", "img", "hr", "meta", "link", "input", "source"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.raiz = No("root", {})
        self.pilha = [self.raiz]

    def handle_starttag(self, tag, attrs):
        no = No(tag, dict(attrs))
        self.pilha[-1].filhos.append(no)
        if tag not in self.VOID:
            self.pilha.append(no)

    def handle_startendtag(self, tag, attrs):
        self.pilha[-1].filhos.append(No(tag, dict(attrs)))

    def handle_endtag(self, tag):
        for i in range(len(self.pilha) - 1, 0, -1):
            if self.pilha[i].tag == tag:
                del self.pilha[i:]
                break

    def handle_data(self, data):
        self.pilha[-1].filhos.append(data)


def parse_html(html: str) -> No:
    p = _Parser()
    p.feed(html or "")
    return p.raiz


def linhas_texto(no: No) -> list[str]:
    linhas = []
    for linha in no.texto().splitlines():
        linha = re.sub(r"\s+", " ", linha).strip()
        if linha:
            linhas.append(linha)
    return linhas


# --------------------------------------------------------------------------
# Evento
# --------------------------------------------------------------------------

DURACAO_HORAS = {
    "futebol": 2.5, "futsal": 2.0, "basquete": 3.0, "vôlei": 3.0,
    "handebol": 2.5, "hóquei": 3.0, "futebol americano": 4.0,
    "lutas": 5.0, "motor": 3.0, "tênis": 4.0, "rugby": 2.5,
}


@dataclass
class Evento:
    esporte: str
    categoria: str          # competição / grupo
    titulo: str
    inicio: datetime        # aware, America/Sao_Paulo
    canais: list[Canal] = field(default_factory=list)
    fontes: list[dict] = field(default_factory=list)  # {nome, url}

    @property
    def mandante_visitante(self) -> tuple[str | None, str | None]:
        m = re.split(r"\s+x\s+", self.titulo, maxsplit=1, flags=re.I)
        if len(m) == 2 and m[0] and m[1]:
            return m[0].strip(), m[1].strip()
        return None, None

    def status(self, agora: datetime) -> str:
        dur = timedelta(hours=DURACAO_HORAS.get(norm(self.esporte), 3.0)
                        if norm(self.esporte) in DURACAO_HORAS else
                        DURACAO_HORAS.get(self.esporte.lower(), 3.0))
        if agora < self.inicio:
            return "agendado"
        if agora <= self.inicio + dur:
            return "ao_vivo"
        return "encerrado"

    def to_dict(self, agora: datetime) -> dict:
        mandante, visitante = self.mandante_visitante
        n_fontes = len({f["nome"] for f in self.fontes})
        if self.canais and n_fontes >= 2:
            confianca = "alta"
        elif self.canais:
            confianca = "media"
        else:
            confianca = "baixa"
        # canal principal para o SantsTV: TV aberta > fechada > youtube > streaming
        ordem_tipo = {"tv_aberta": 0, "tv_fechada": 1, "youtube": 2,
                      "streaming": 3, "outro": 4}
        principal = min(self.canais, key=lambda c: ordem_tipo.get(c.tipo, 4),
                        default=None)
        return {
            "id": f"{self.inicio:%Y-%m-%d-%H%M}-{slug(self.titulo)}",
            "esporte": self.esporte,
            "categoria": self.categoria,
            "titulo": self.titulo,
            "mandante": mandante,
            "visitante": visitante,
            "data": f"{self.inicio:%Y-%m-%d}",
            "hora": f"{self.inicio:%H:%M}",
            "inicio_iso": self.inicio.isoformat(),
            "status": self.status(agora),
            "status_estimado": True,
            "transmissao": "confirmada" if self.canais else "a_confirmar",
            "canais": [c.to_dict() for c in self.canais],
            "confianca": confianca,
            "fontes": self.fontes,
            "santstv": {
                "canais_chave": [c.chave for c in self.canais],
                "canal_principal_chave": principal.chave if principal else None,
            },
        }


def limpar_titulo(titulo: str) -> str:
    titulo = re.sub(r"\s+", " ", titulo or "").strip(" -–—")
    return titulo


def separar_categoria(titulo: str, categoria_padrao: str) -> tuple[str, str]:
    """'Premier League: Fulham x Brentford' -> ('Premier League', 'Fulham x Brentford')."""
    if ":" in titulo:
        esquerda, direita = titulo.split(":", 1)
        if 2 <= len(esquerda.strip()) <= 45 and direita.strip():
            return esquerda.strip(), direita.strip()
    return categoria_padrao, titulo


# --------------------------------------------------------------------------
# Fonte 1: OndeAssistir — agenda estruturada por dia (?oa_dia=AAAA-MM-DD)
# --------------------------------------------------------------------------

def parse_ondeassistir(html: str, dia: date, url: str) -> list[Evento]:
    raiz = parse_html(html)
    eventos: list[Evento] = []
    secoes = raiz.buscar(lambda n: "data-oa-modality" in n.attrs)
    for secao in secoes:
        esporte = secao.attrs.get("data-oa-modality") or "Esporte"
        # competições dentro da seção; se não houver, trata a seção inteira
        grupos = secao.buscar(lambda n: "oa2-competition" in n.classes()) or [secao]
        for grupo in grupos:
            h4 = grupo.primeiro(lambda n: n.tag == "h4")
            categoria_grupo = limpar_titulo(h4.texto()).title() if h4 else esporte
            for art in grupo.buscar(lambda n: "oa2-event" in n.classes()):
                inicio = None
                bruto = art.attrs.get("data-start") or ""
                try:
                    inicio = datetime.fromisoformat(bruto).replace(tzinfo=TZ)
                except ValueError:
                    t = art.primeiro(lambda n: "oa2-time" in n.classes())
                    m = re.search(r"(\d{1,2})h(\d{2})", t.texto() if t else "")
                    if m:
                        inicio = datetime.combine(
                            dia, dtime(int(m.group(1)), int(m.group(2))), TZ)
                if inicio is None:
                    continue
                nome_no = art.primeiro(lambda n: "oa2-event-name" in n.classes())
                titulo = limpar_titulo(nome_no.texto() if nome_no else "")
                if not titulo:
                    continue
                categoria, titulo = separar_categoria(titulo, categoria_grupo)
                bc = art.primeiro(lambda n: "oa2-broadcast" in n.classes())
                canais = dividir_canais(bc.texto() if bc else "")
                eventos.append(Evento(
                    esporte=esporte, categoria=categoria, titulo=titulo,
                    inicio=inicio, canais=canais,
                    fontes=[{"nome": "OndeAssistir", "url": url}],
                ))
    return eventos


# --------------------------------------------------------------------------
# Fontes 2 e 3: agendas em texto (Antenados / Auvaro Maia)
# Linhas no formato: 14h00 – Competição: Time A x Time B – Canal 1, Canal 2
# --------------------------------------------------------------------------

ESPORTES_POR_TITULO = [
    ("futebol americano", "Futebol Americano"), ("futsal", "Futsal"),
    ("futevôlei", "Futevôlei"), ("basquete", "Basquete"),
    ("vôlei de praia", "Vôlei de Praia"), ("vôlei", "Vôlei"),
    ("handebol", "Handebol"), ("hóquei", "Hóquei"),
    ("automobilismo", "Motor"), ("motor", "Motor"), ("lutas", "Lutas"),
    ("rugby", "Rugby"), ("tênis de mesa", "Tênis de Mesa"),
    ("tênis", "Tênis"), ("golfe", "Golfe"), ("skate", "Skate"),
    ("vela", "Vela"), ("surfe", "Surfe"), ("triatlo", "Triatlo"),
    ("esportes de inverno", "Esportes de Inverno"), ("futebol", "Futebol"),
]

LINHA_EVENTO = re.compile(
    r"^(\d{1,2})h(\d{2})?\s*[–—-]\s*(.+)$"
)


def esporte_do_titulo(titulo_secao: str, atual: str) -> str:
    n = norm(titulo_secao)
    for chave, esporte in ESPORTES_POR_TITULO:
        if norm(chave) in n:
            return esporte
    return atual


def parse_agenda_texto(linhas: list[str], dia: date, fonte: str,
                       url: str) -> list[Evento]:
    eventos: list[Evento] = []
    esporte = "Futebol"
    categoria_secao = ""
    for linha in linhas:
        m = LINHA_EVENTO.match(linha)
        if not m:
            # formato em duas linhas: canais na linha seguinte ao evento
            if eventos and not eventos[-1].canais and len(linha) <= 90:
                n_linha = norm(linha)
                conhecidos = {norm(nome) for nome, _ in CANAIS_CONHECIDOS.values()}
                if n_linha.startswith("youtube") or any(
                        k in n_linha for k in conhecidos if len(k) > 3):
                    eventos[-1].canais = dividir_canais(linha)
                    continue
            # possível título de seção (curto, sem horário)
            if 3 <= len(linha) <= 60 and not re.search(r"\d{1,2}h\d{2}", linha):
                novo = esporte_do_titulo(linha, esporte)
                if novo != esporte or linha.isupper() or linha[0] in "⚽🏀🏐🏈🏎🏉🎾⛳🛹⛵🏄":
                    esporte = novo
                    categoria_secao = re.sub(r"^[^\wÀ-ÿ]+", "", linha).strip()
            continue
        hora, minuto, resto = int(m.group(1)), int(m.group(2) or 0), m.group(3)
        if hora > 23 or minuto > 59:
            continue
        # separa canais: último segmento após ' – ' (título pode ter ' - ')
        partes = re.split(r"\s+[–—]\s+", resto)
        if len(partes) >= 2:
            titulo_bruto, canais_bruto = " – ".join(partes[:-1]), partes[-1]
        else:
            titulo_bruto, canais_bruto = resto, ""
        titulo_bruto = limpar_titulo(titulo_bruto)
        if not titulo_bruto or len(titulo_bruto) < 3:
            continue
        categoria, titulo = separar_categoria(
            titulo_bruto, categoria_secao or esporte)
        eventos.append(Evento(
            esporte=esporte, categoria=categoria, titulo=titulo,
            inicio=datetime.combine(dia, dtime(hora, minuto), TZ),
            canais=dividir_canais(canais_bruto),
            fontes=[{"nome": fonte, "url": url}],
        ))
    return eventos


def parse_antenados(html: str, dia: date, url: str) -> list[Evento]:
    raiz = parse_html(html)
    corpo = (raiz.primeiro(lambda n: n.attrs.get("id") == "post-body")
             or raiz.primeiro(lambda n: "post-body" in n.classes())
             or raiz)
    return parse_agenda_texto(linhas_texto(corpo), dia,
                              "Antenados na TV e Streaming", url)


def parse_auvaro_conteudo(html_conteudo: str, dia: date, url: str) -> list[Evento]:
    raiz = parse_html(html_conteudo)
    return parse_agenda_texto(linhas_texto(raiz), dia, "Auvaro Maia", url)


# --------------------------------------------------------------------------
# Fonte 4: OddsFutebol — futebol hoje/amanhã, itens estruturados
# --------------------------------------------------------------------------

def parse_oddsfutebol(html: str, url: str) -> list[Evento]:
    raiz = parse_html(html)
    eventos: list[Evento] = []
    for li in raiz.buscar(lambda n: n.tag == "li"):
        tempo = li.primeiro(lambda n: n.tag == "time" and "of-jh-t" in n.classes())
        jogo = li.primeiro(lambda n: "of-jh-m" in n.classes())
        if tempo is None or jogo is None:
            continue
        try:
            inicio = datetime.fromisoformat(
                (tempo.attrs.get("datetime") or "").replace("Z", "+00:00")
            ).astimezone(TZ)
        except ValueError:
            continue
        comp = li.primeiro(lambda n: "of-jh-c" in n.classes())
        tv = li.primeiro(lambda n: "of-jh-tv" in n.classes())
        titulo = limpar_titulo(jogo.texto())
        if not titulo:
            continue
        # canais podem vir separados por '·'
        canais = dividir_canais(tv.texto() if tv else "")
        eventos.append(Evento(
            esporte="Futebol",
            categoria=limpar_titulo(comp.texto()) if comp else "Futebol",
            titulo=titulo, inicio=inicio, canais=canais,
            fontes=[{"nome": "OddsFutebol", "url": url}],
        ))
    return eventos


# --------------------------------------------------------------------------
# Deduplicação entre fontes
# --------------------------------------------------------------------------

ALIASES_TIME = {
    "colonia": "koln", "1 fc koln": "koln", "fc koln": "koln",
    "psg": "paris saint germain", "paris sg": "paris saint germain",
    "inter de milao": "inter", "internazionale": "inter",
    "atletico mg": "atletico mineiro", "atletico mineiro": "atletico mineiro",
    "rb bragantino": "bragantino", "red bull bragantino": "bragantino",
    "mamelodi sundowns": "mamelodi", "mamelodi": "mamelodi",
    "ipswich town": "ipswich", "leeds united": "leeds",
    "newcastle united": "newcastle", "west ham united": "west ham",
    "brighton hove albion": "brighton", "betis": "real betis",
    "real betis": "real betis", "racing santander": "racing",
    "stuttgart": "stuttgart", "vfb stuttgart": "stuttgart",
    "borussia monchengladbach": "monchengladbach",
    "monchengladbach": "monchengladbach", "gladbach": "monchengladbach",
    "eintracht frankfurt": "frankfurt", "frankfurt": "frankfurt",
    "bayern de munique": "bayern munchen", "bayern munchen": "bayern munchen",
    "bayern munich": "bayern munchen", "hoffenheim": "hoffenheim",
    "tsg hoffenheim": "hoffenheim",
}


def norm_time(nome: str) -> str:
    n = norm(nome)
    n = re.sub(r"\b(fc|cf|sc|ec|ac|cd|ud|sd|club|clube|de|do|da)\b", " ", n)
    n = re.sub(r"\s+", " ", n).strip()
    return ALIASES_TIME.get(n, n)


def tokens_titulo(titulo: str) -> set[str]:
    partes = re.split(r"\s+x\s+", titulo, flags=re.I)
    tokens: set[str] = set()
    for parte in partes:
        tokens.update(norm_time(parte).split())
    return {t for t in tokens if len(t) > 2}


def mesmo_evento(a: Evento, b: Evento) -> bool:
    if a.inicio.date() != b.inicio.date():
        return False
    # esporte compatível (futebol feminino/base contam como futebol)
    ea, eb = norm(a.esporte), norm(b.esporte)
    if ea != eb and not (ea.startswith("futebol") and eb.startswith("futebol")):
        return False
    ta, tb = tokens_titulo(a.titulo), tokens_titulo(b.titulo)
    if not ta or not tb:
        return False
    inter = len(ta & tb)
    jaccard = inter / len(ta | tb)
    contencao = inter / min(len(ta), len(tb))
    dif_min = abs((a.inicio - b.inicio).total_seconds()) / 60
    if dif_min <= 5:
        return jaccard >= 0.45 or contencao >= 0.7
    if dif_min <= 120:  # fontes divergem de horário às vezes; exige título forte
        return jaccard >= 0.8
    return False


PRIORIDADE_FONTE = {"OndeAssistir": 0, "Antenados na TV e Streaming": 1,
                    "Auvaro Maia": 2, "OddsFutebol": 3}


def deduplicar(eventos: list[Evento]) -> list[Evento]:
    ordenados = sorted(
        eventos,
        key=lambda e: (min(PRIORIDADE_FONTE.get(f["nome"], 9) for f in e.fontes),
                       e.inicio, norm(e.titulo)),
    )
    resultado: list[Evento] = []
    for ev in ordenados:
        alvo = next((r for r in resultado if mesmo_evento(r, ev)), None)
        if alvo is None:
            resultado.append(ev)
            continue
        # une canais e fontes; mantém título/horário da fonte prioritária
        chaves = {c.chave for c in alvo.canais}
        for canal in ev.canais:
            if canal.chave not in chaves:
                alvo.canais.append(canal)
                chaves.add(canal.chave)
        urls = {(f["nome"], f["url"]) for f in alvo.fontes}
        for fonte in ev.fontes:
            if (fonte["nome"], fonte["url"]) not in urls:
                alvo.fontes.append(fonte)
        if len(ev.titulo) > len(alvo.titulo) and norm(ev.titulo).startswith(norm(alvo.titulo)[:12]):
            alvo.titulo = ev.titulo
    for ev in resultado:
        ev.canais.sort(key=lambda c: ({"tv_aberta": 0, "tv_fechada": 1,
                                       "youtube": 2, "streaming": 3}.get(c.tipo, 4),
                                      c.nome.lower()))
        ev.fontes.sort(key=lambda f: PRIORIDADE_FONTE.get(f["nome"], 9))
    resultado.sort(key=lambda e: (e.inicio, 0 if norm(e.esporte).startswith("futebol") else 1,
                                  norm(e.esporte), norm(e.titulo)))
    return resultado


def eh_futebol(evento: Evento) -> bool:
    """Futebol de campo (incl. feminino/base). Fora: futsal, futevôlei e
    futebol americano, que as fontes trazem como esportes separados."""
    n = norm(evento.esporte)
    return n == "futebol" or (n.startswith("futebol ")
                              and "americano" not in n)


def filtrar_futebol(eventos: list[Evento]) -> list[Evento]:
    return [e for e in eventos if eh_futebol(e)]


# --------------------------------------------------------------------------
# Coleta HTTP educada: robots.txt, cache local, pausa entre requisições
# --------------------------------------------------------------------------

class Coletor:
    def __init__(self, cache_dir: Path | None, ttl_min: int = 50):
        self.cache_dir = cache_dir
        self.ttl = ttl_min * 60
        self._robots: dict[str, urllib.robotparser.RobotFileParser] = {}
        self._ultima = 0.0

    def _permitido(self, url: str) -> bool:
        partes = urllib.parse.urlparse(url)
        host = f"{partes.scheme}://{partes.netloc}"
        if host not in self._robots:
            rp = urllib.robotparser.RobotFileParser()
            rp.set_url(host + "/robots.txt")
            try:
                # busca com nosso User-Agent: alguns sites barram o UA padrão
                # do urllib e um 403 no robots seria lido como "proibido tudo"
                req = urllib.request.Request(host + "/robots.txt",
                                             headers={"User-Agent": USER_AGENT})
                with urllib.request.urlopen(req, timeout=15) as resp:
                    texto = resp.read().decode("utf-8", errors="replace")
                rp.parse(texto.splitlines())
            except urllib.error.HTTPError as exc:
                if exc.code in (401, 403):
                    rp.parse(["User-agent: *", "Disallow: /"])
                # 404 e afins: sem robots, coleta permitida
            except Exception as exc:  # sem robots legível: segue com cautela
                log.warning("robots.txt ilegível em %s (%s); seguindo", host, exc)
            self._robots[host] = rp
        return self._robots[host].can_fetch(USER_AGENT, url)

    def buscar(self, url: str) -> str:
        if self.cache_dir:
            chave = hashlib.sha256(url.encode()).hexdigest()[:24]
            arquivo = self.cache_dir / f"{chave}.html"
            if arquivo.exists() and time.time() - arquivo.stat().st_mtime < self.ttl:
                log.info("cache: %s", url)
                return arquivo.read_text(encoding="utf-8", errors="replace")
        if not self._permitido(url):
            raise PermissionError(f"robots.txt não permite coletar {url}")
        espera = 1.0 - (time.time() - self._ultima)
        if espera > 0:
            time.sleep(espera)
        req = urllib.request.Request(url, headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/json;q=0.9,*/*;q=0.5",
            "Accept-Language": "pt-BR,pt;q=0.9",
        })
        self._ultima = time.time()
        with urllib.request.urlopen(req, timeout=30) as resp:
            dados = resp.read()
            charset = resp.headers.get_content_charset() or "utf-8"
        texto = dados.decode(charset, errors="replace")
        if self.cache_dir:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            arquivo.write_text(texto, encoding="utf-8")
        log.info("ok (%d bytes): %s", len(dados), url)
        return texto


def url_antenados(dia: date) -> str:
    return ("https://www.antenadosnatvestreaming.com/"
            f"{dia:%Y/%m}/agenda-esportiva-tv-streaming-{dia:%d-%m-%Y}.html")


def coletar(coletor: Coletor, hoje: date, dias: int) -> tuple[list[Evento], list[dict]]:
    """Coleta todas as fontes; falha de uma não derruba as outras."""
    eventos: list[Evento] = []
    relatorio: list[dict] = []

    def registrar(nome: str, url: str, fn):
        try:
            achados = fn()
            eventos.extend(achados)
            relatorio.append({"nome": nome, "url": url, "eventos": len(achados),
                              "erro": None})
            log.info("%s: %d eventos", nome, len(achados))
        except Exception as exc:
            relatorio.append({"nome": nome, "url": url, "eventos": 0,
                              "erro": f"{type(exc).__name__}: {exc}"})
            log.warning("%s falhou (%s): %s", nome, url, exc)

    # 1) OndeAssistir — um pedido por dia da janela (produto: só hoje)
    for i in range(dias):
        dia = hoje + timedelta(days=i)
        url = f"https://ondeassistir.net.br/?oa_dia={dia.isoformat()}"
        registrar("OndeAssistir", url,
                  lambda u=url, d=dia: parse_ondeassistir(coletor.buscar(u), d, u))

    # 2) Antenados — hoje e amanhã. O slug do post varia, então a descoberta
    # é pelo feed público do Blogger (1 requisição, já traz o conteúdo);
    # a URL determinística por data fica como reserva.
    def antenados() -> list[Evento]:
        feed = ("https://www.antenadosnatvestreaming.com/feeds/posts/default"
                "?alt=json&max-results=10&q=agenda%20esportiva")
        dados = json.loads(coletor.buscar(feed))
        achados: list[Evento] = []
        dias_ok: set[date] = set()
        for entrada in dados.get("feed", {}).get("entry", []):
            titulo_post = (entrada.get("title") or {}).get("$t") or ""
            conteudo = (entrada.get("content") or {}).get("$t") or ""
            link = next((l["href"] for l in entrada.get("link", [])
                         if l.get("rel") == "alternate"), feed)
            for i in range(min(dias, 2)):
                dia = hoje + timedelta(days=i)
                if dia in dias_ok:
                    continue
                if f"({dia:%d/%m})" in titulo_post or f"{dia:%d/%m/%Y}" in conteudo[:2000]:
                    achados.extend(parse_antenados(conteudo, dia, link))
                    dias_ok.add(dia)
        for i in range(min(dias, 2)):
            dia = hoje + timedelta(days=i)
            if dia not in dias_ok:
                url = url_antenados(dia)
                try:
                    achados.extend(parse_antenados(coletor.buscar(url), dia, url))
                except Exception as exc:
                    log.warning("Antenados %s sem post (%s)", dia, exc)
        return achados

    registrar("Antenados na TV e Streaming",
              "https://www.antenadosnatvestreaming.com/", antenados)

    # 3) Auvaro Maia — descoberta via WP REST (hoje e amanhã)
    def auvaro() -> list[Evento]:
        api = ("https://auvaromaia.com/wp-json/wp/v2/posts"
               "?search=agenda%20esportiva&per_page=10"
               "&_fields=date,link,title,content")
        posts = json.loads(coletor.buscar(api))
        achados: list[Evento] = []
        for post in posts:
            conteudo = (post.get("content") or {}).get("rendered") or ""
            titulo_post = re.sub(r"<[^>]+>", "", (post.get("title") or {}).get("rendered") or "")
            for i in range(min(dias, 2)):
                dia = hoje + timedelta(days=i)
                if f"{dia:%d/%m/%Y}" in conteudo or f"({dia.day:02d})" in titulo_post \
                        or f"({dia.day})" in titulo_post:
                    achados.extend(parse_auvaro_conteudo(
                        conteudo, dia, post.get("link") or api))
                    break
        return achados

    registrar("Auvaro Maia", "https://auvaromaia.com/", auvaro)

    # 4) OddsFutebol — futebol hoje/amanhã
    url_odds = "https://oddsfutebol.com/jogos-hoje/"
    registrar("OddsFutebol", url_odds,
              lambda: parse_oddsfutebol(coletor.buscar(url_odds), url_odds))

    return eventos, relatorio


def coletar_fixtures(pasta: Path, dia: date) -> tuple[list[Evento], list[dict]]:
    eventos: list[Evento] = []
    relatorio: list[dict] = []
    mapa = [
        ("OndeAssistir", "ondeassistir.html",
         lambda h: parse_ondeassistir(h, dia, "fixture://ondeassistir")),
        ("Antenados na TV e Streaming", "antenados.html",
         lambda h: parse_antenados(h, dia, "fixture://antenados")),
        ("Auvaro Maia", "auvaro.html",
         lambda h: parse_auvaro_conteudo(h, dia, "fixture://auvaro")),
        ("OddsFutebol", "oddsfutebol.html",
         lambda h: parse_oddsfutebol(h, "fixture://oddsfutebol")),
    ]
    for nome, arquivo, fn in mapa:
        caminho = pasta / arquivo
        if not caminho.exists():
            relatorio.append({"nome": nome, "url": str(caminho), "eventos": 0,
                              "erro": "fixture ausente"})
            continue
        achados = fn(caminho.read_text(encoding="utf-8"))
        eventos.extend(achados)
        relatorio.append({"nome": nome, "url": str(caminho),
                          "eventos": len(achados), "erro": None})
    return eventos, relatorio


# --------------------------------------------------------------------------
# Saídas
# --------------------------------------------------------------------------

def montar_payload(eventos: list[Evento], agora: datetime,
                   relatorio: list[dict], hoje: date,
                   somente_futebol: bool = True,
                   dias: int = DIAS_PRODUTO) -> dict:
    return {
        "versao": 1,
        "gerado_em": agora.isoformat(),
        "fuso_horario": "America/Sao_Paulo",
        "hoje": hoje.isoformat(),
        "escopo": "futebol" if somente_futebol else "todos_os_esportes",
        "dias": dias,
        "total": len(eventos),
        "fontes_coletadas": relatorio,
        "aviso": ("Horários de Brasília. Status (agendado/ao vivo/encerrado) é "
                  "estimativa por janela de tempo. Canal sem confirmação nas "
                  "fontes fica como 'a confirmar'. Programação sujeita a "
                  "alterações pelas emissoras."),
        "jogos": [e.to_dict(agora) for e in eventos],
    }


def escrever_json(caminho: Path, payload: dict) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                       encoding="utf-8")


def tabela_readme(eventos_hoje: list[Evento], agora: datetime,
                  relatorio: list[dict],
                  somente_futebol: bool = True) -> str:
    rotulo = "jogos de futebol" if somente_futebol else "eventos"
    linhas = [
        "<!-- JOGOS:INICIO (gerado por scripts/atualizar.py — não editar à mão) -->",
        f"**Atualizado em {agora:%d/%m/%Y às %H:%M} (horário de Brasília)** · "
        f"{len(eventos_hoje)} {rotulo} hoje",
        "",
    ]
    if somente_futebol:
        linhas += ["| Hora | Competição | Jogo | Canais |",
                   "|---|---|---|---|"]
    else:
        linhas += ["| Hora | Esporte | Competição | Jogo / evento | Canais |",
                   "|---|---|---|---|---|"]
    for ev in eventos_hoje:
        canais = ", ".join(c.nome for c in ev.canais) or "a confirmar"
        titulo = ev.titulo.replace("|", "\\|")
        if somente_futebol:
            linhas.append(f"| {ev.inicio:%H:%M} | {ev.categoria} "
                          f"| {titulo} | {canais} |")
        else:
            linhas.append(f"| {ev.inicio:%H:%M} | {ev.esporte} | {ev.categoria} "
                          f"| {titulo} | {canais} |")
    fontes_ok = sorted({r["nome"] for r in relatorio if not r["erro"] and r["eventos"]})
    linhas += ["", f"Fontes desta coleta: {', '.join(fontes_ok) or '—'}. "
                   "Programação sujeita a alterações pelas emissoras.",
               "<!-- JOGOS:FIM -->"]
    return "\n".join(linhas)


def atualizar_readme(caminho: Path, tabela: str) -> None:
    if caminho.exists():
        texto = caminho.read_text(encoding="utf-8")
        novo = re.sub(r"<!-- JOGOS:INICIO.*?<!-- JOGOS:FIM -->", tabela,
                      texto, flags=re.S)
        if novo == texto and "JOGOS:INICIO" not in texto:
            novo = texto.rstrip() + "\n\n" + tabela + "\n"
    else:
        novo = "# Sants Jogos do Dia\n\n" + tabela + "\n"
    caminho.write_text(novo, encoding="utf-8")


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Coleta jogos de futebol do dia e canais de transmissão")
    ap.add_argument("--dias", type=int, default=None,
                    help="dias da janela; só vale junto de --varios-dias "
                         "(o produto é de 1 dia: sem --varios-dias, "
                         "--dias N é ignorado com aviso)")
    ap.add_argument("--varios-dias", action="store_true",
                    help="opção consciente para voltar a coletar vários "
                         "dias (use com --dias N; padrão: só hoje)")
    ap.add_argument("--fixture", type=Path, default=None,
                    help="pasta com fixtures HTML para rodar offline")
    ap.add_argument("--data", default=None,
                    help="data de referência AAAA-MM-DD (padrão: hoje em Brasília)")
    ap.add_argument("--saida", type=Path, default=ROOT,
                    help="pasta raiz de saída (padrão: raiz do repositório)")
    ap.add_argument("--sem-cache", action="store_true", help="ignora o cache local")
    ap.add_argument("--todos-esportes", action="store_true",
                    help="publica todos os esportes (padrão: somente futebol)")
    args = ap.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    agora = datetime.now(TZ)
    hoje = date.fromisoformat(args.data) if args.data else agora.date()
    if args.data:
        agora = datetime.combine(hoje, agora.timetz())

    dias = resolver_dias(args.dias, args.varios_dias)
    if args.dias and args.dias != DIAS_PRODUTO and not args.varios_dias:
        log.warning("--dias %d ignorado: o produto é de apenas 1 dia "
                    "(hoje). Para voltar a vários dias, use "
                    "--varios-dias --dias %d.", args.dias, args.dias)

    if args.fixture:
        eventos_brutos, relatorio = coletar_fixtures(args.fixture, hoje)
    else:
        coletor = Coletor(None if args.sem_cache else ROOT / ".cache")
        eventos_brutos, relatorio = coletar(coletor, hoje, dias)

    if not eventos_brutos:
        log.error("Nenhuma fonte retornou eventos; mantendo arquivos anteriores.")
        for r in relatorio:
            if r["erro"]:
                log.error("  %s: %s", r["nome"], r["erro"])
        return 1

    eventos = deduplicar(eventos_brutos)
    # mantém só a janela pedida (fontes podem trazer dia extra)
    limite = hoje + timedelta(days=dias)
    eventos = [e for e in eventos if hoje <= e.inicio.date() < limite]
    somente_futebol = not args.todos_esportes
    if somente_futebol:
        eventos = filtrar_futebol(eventos)
    eventos_hoje = [e for e in eventos if e.inicio.date() == hoje]

    payload = montar_payload(eventos, agora, relatorio, hoje, somente_futebol,
                             dias)
    payload_hoje = montar_payload(eventos_hoje, agora, relatorio, hoje,
                                  somente_futebol, dias)
    escrever_json(args.saida / "data" / "jogos.json", payload)
    escrever_json(args.saida / "data" / "jogos-hoje.json", payload_hoje)
    atualizar_readme(args.saida / "README.md",
                     tabela_readme(eventos_hoje, agora, relatorio,
                                   somente_futebol))

    com_canal = sum(1 for e in eventos if e.canais)
    log.info("Total: %d %s (%d hoje), %d com canal confirmado, %d a confirmar",
             len(eventos),
             "jogos de futebol" if somente_futebol else "eventos",
             len(eventos_hoje), com_canal, len(eventos) - com_canal)
    for r in relatorio:
        log.info("  fonte %-28s %3d eventos %s", r["nome"], r["eventos"],
                 f"ERRO: {r['erro']}" if r["erro"] else "")
    return 0


if __name__ == "__main__":
    sys.exit(main())
