# Sants Jogos do Dia

Agenda pública brasileira **somente de futebol** e **apenas do dia
atual** (America/Sao_Paulo), atualizada automaticamente: os jogos de
**hoje** — incluindo futebol feminino e de base —, com **data, horário de
Brasília e canais de transmissão** (TV aberta, TV fechada, streaming e
YouTube). Futsal, futebol americano e os demais esportes ficam de fora, e
jogos de amanhã em diante também não entram.

Sem API paga e sem chave: a coleta é feita por pesquisa em fontes públicas da
internet, de hora em hora, pelo GitHub Actions.

## Jogos de hoje

<!-- JOGOS:INICIO (gerado por scripts/atualizar.py — não editar à mão) -->
**Atualizado em 02/01/2027 às 04:54 (horário de Brasília)** · 58 jogos de futebol hoje

| Hora | Competição | Jogo | Canais |
|---|---|---|---|
| 01:00 | Australiano | Wellington Phoenix x Newcastle Jets | Canal GOL Brasil, YouTube A-Leagues, YouTube Aleagues |
| 03:00 | Australiano | Canberra United x Melbourne Victory | Canal GOL Brasil |
| 05:40 | Australiano | Sidney x Brisbane Roar | Canal GOL Brasil |
| 08:30 | Série A | Cagliari x Genoa | Disney+ |
| 08:45 | Copinha | América x Athletic/MG | YouTube Paulistão, Paulistão |
| 09:30 | Premier League | Brighton x Manchester United | ESPN, Disney+ |
| 09:30 | Escocês | Dundee x Dundee United | Canal GOL Brasil |
| 09:30 | Campeonato Escocês | Dundee x Dundee Utd | a confirmar |
| 10:00 | LaLiga2 | Eibar x Real Sociedad B | DAZN |
| 10:00 | LaLiga | Rayo Vallecano x Atlético de Madrid | CazéTV |
| 10:30 | Campeonato Saudita | Al-Faisaly x Al Riyadh | a confirmar |
| 11:00 | Série A | Fiorentina x Lazio | SportyNet, YouTube SportyNet, Disney+ |
| 11:00 | Série A | Torino x Venezia | ESPN 2, Disney+ |
| 11:55 | CAMPEONATO SAUDITA | Al Diriyah x Al Shabab | Canal GOAT |
| 11:55 | Saudita | Al Diriyan x Al Shabab | Canal GOAT |
| 12:00 | Premier League | Arsenal x Ipswich | CazéTV, Disney+ |
| 12:00 | Premier League | Brentford x Crystal Palace | ESPN 4, Disney+ |
| 12:00 | Campeonato Escocês | Falkirk x Hibernian | a confirmar |
| 12:00 | Campeonato Escocês | Heart Of Midlothian x Kilmarnock | a confirmar |
| 12:00 | Premier League | Liverpool x Coventry | ESPN, Disney+ |
| 12:00 | Campeonato Escocês | Motherwell x ST Johnstone | a confirmar |
| 12:00 | Premier League | Nottingham x Fulham | YouTube Espn Brasil, Disney+ |
| 12:00 | Premier League | Sunderland x Hull City | Disney+ |
| 12:15 | LaLiga2 | Girona x Sabadell | DAZN |
| 12:15 | LaLiga | Levante x Valência | CazéTV |
| 13:00 | Ligue 1 | Brest x Marseille | XSports, CazéTV |
| 13:00 | CAMPEONATO FRANCÊS | Brest x Olympique de Marselha | XSports, CazéTV |
| 13:00 | Ligue 1 | Stade Brestois 29 x Marseille | a confirmar |
| 13:30 | Campeonato Saudita | Al-Qadisiyah x Al Khaleej Saihat | a confirmar |
| 13:30 | Saudita | Al Qadsiah x Al Khaleej | Band, BandSports, Canal GOAT, Esporte na Band |
| 14:00 | Série A | Roma x Frosinone | CazéTV, Disney+ |
| 14:30 | Premier League | Bournemouth x Aston Villa | ESPN, Disney+ |
| 14:30 | LaLiga | Real Sociedad x Osasuna | CazéTV |
| 14:30 | LaLiga2 | Valladolid x Burgos | DAZN |
| 15:00 | NBA | Charlotte Hornets x Cleveland Cavaliers | NBA Brasil |
| 15:00 | Copinha | Grêmio x Araucária | YouTube Paulistão, Paulistão |
| 15:00 | Jamaicano | Springers United x Federal United | DAZN |
| 16:30 | CAMPEONATO PERNAMBUCANO | Sport-PE x Decisão-PE | Globo, YouTube TV FPF |
| 16:45 | Série A | Monza x Milan | SportyNet, YouTube SportyNet, Disney+ |
| 17:00 | LaLiga | Espanyol x Barcelona | CazéTV |
| 17:00 | CAMPEONATO ESPANHOL | Granada x Almería | DAZN |
| 17:00 | LaLiga2 | Granada x Ameria | DAZN |
| 17:00 | Ligue 1 | Lorient x Auxerre | CazéTV |
| 17:00 | Ligue 1 | Monaco x Nice | XSports, CazéTV |
| 17:00 | Jamaicano | Real Mobay x Frazsiers Whip | DAZN |
| 17:00 | Ligue 1 | Toulouse x Angers | CazéTV |
| 17:00 | Ligue 1 | Troyes x Rennes | CazéTV, CNN Esportes, Itatiaia Esporte |
| 17:30 | Liga Portugal | Sporting x Santa Clara | ESPN |
| 19:00 | Copinha | Atlético-MG x Ponte Preta-SP | CazéTV |
| 19:00 | NBA | Denver Nuggets x New York Knicks | ESPN 2 |
| 21:00 | NBA | Indiana Pacers x Minnesota Timberwolves | NBA League Pass |
| 21:00 | NBA | New Orleans Pelicans x Miami Heat | NBA League Pass |
| 21:15 | Copinha | Francana x União Atlético/TO | YouTube Paulistão, Paulistão |
| 21:30 | NBA | Atlanta Hawks x Dallas Mavericks | NBA League Pass |
| 22:00 | NBA | Chicago Bulls x Los Angeles Lakers | ESPN 2 |
| 22:00 | NBA | Oklahoma City Thunder x Utah Jazz | NBA League Pass |
| 22:30 | NBA | Golden State Warriors x Brooklyn Nets | NBA League Pass |
| 23:00 | NBA | Phoenix Suns x Sacramento Kings | NBA League Pass |

Fontes desta coleta: Auvaro Maia, OddsFutebol, OndeAssistir. Programação sujeita a alterações pelas emissoras.
<!-- JOGOS:FIM -->

## Como usar os dados

- [`data/jogos.json`](data/jogos.json) — só os jogos de futebol de hoje
  (campo `"dias": 1`).
- [`data/jogos-hoje.json`](data/jogos-hoje.json) — o mesmo conteúdo de
  jogos, mantido para quem já consome esse arquivo.
- Página de consulta (GitHub Pages): `index.html`, com busca e filtro por
  canal, só com os jogos de hoje.

Cada jogo traz, entre outros campos:

```json
{
  "esporte": "Futebol",
  "categoria": "Premier League",
  "titulo": "Fulham x Brentford",
  "mandante": "Fulham",
  "visitante": "Brentford",
  "data": "2026-12-12",
  "hora": "12:00",
  "inicio_iso": "2026-12-12T12:00:00-03:00",
  "status": "agendado",
  "status_estimado": true,
  "transmissao": "confirmada",
  "canais": [
    { "nome": "ESPN 4", "chave": "espn4", "tipo": "tv_fechada" },
    { "nome": "Disney+", "chave": "disney-plus", "tipo": "streaming" }
  ],
  "confianca": "alta",
  "fontes": [{ "nome": "OndeAssistir", "url": "https://ondeassistir.net.br/?oa_dia=2026-12-12" }],
  "santstv": { "canais_chave": ["espn4", "disney-plus"], "canal_principal_chave": "espn4" }
}
```

O campo `santstv.canal_principal_chave` (e `canais_chave`) é a chave
normalizada do canal — `globo`, `sportv`, `sportv2`, `espn`, `espn4`,
`premiere`, `bandsports`, `cazetv`, `ge-tv`… — pensada para ligar o jogo ao
canal correspondente numa lista de canais (aba “Jogos de hoje” do SantsTV
Pro Max). Variações das fontes (`SporTV`, `TV Globo`, `GETV`, `ESPN4`) são
normalizadas para a mesma chave.

## Como funciona

`scripts/atualizar.py` (Python 3, só biblioteca padrão) coleta quatro fontes
públicas, sem login, respeitando o `robots.txt` de cada site, com pausa entre
requisições, cache local e identificação no User-Agent:

1. **OndeAssistir** (ondeassistir.net.br) — agenda de todos os esportes com
   URL por dia (`/?oa_dia=AAAA-MM-DD`); é a fonte principal.
2. **Antenados na TV e Streaming** — agenda diária de todos os esportes,
   URL determinística por data.
3. **Auvaro Maia** — agenda esportiva diária, descoberta via API pública do
   WordPress do próprio site.
4. **OddsFutebol** — futebol do dia, como confirmação independente.

Mesmo que uma fonte traga jogos de amanhã, eles são descartados: a janela
publicada é sempre só o dia atual.

O mesmo jogo vindo de várias fontes é deduplicado (times normalizados +
horário), os canais são unidos e a `confianca` sobe para `alta` quando 2 ou
mais fontes confirmam. Se uma fonte falhar ou mudar de formato, as outras
seguram a coleta; se todas falharem, os arquivos anteriores são mantidos.

Só são aproveitados dados factuais (jogo, data, hora, competição, canal) —
nenhum texto de artigo é copiado — e cada jogo guarda a atribuição das fontes.

## Limites honestos

- **“Todos os jogos do mundo” não é garantido.** A cobertura é a das fontes:
  bem ampla nas competições de futebol com transmissão no Brasil, mas um jogo
  sem transmissão confirmada pode não aparecer.
- **Canal pode mudar.** Emissoras alteram a grade; confira na emissora em
  jogos importantes. Sem confirmação em nenhuma fonte, o canal fica como
  **“a confirmar”** — nunca é chutado a partir de rodadas anteriores.
- **Status é estimativa.** `agendado` / `ao_vivo` / `encerrado` é calculado
  por janela de tempo a partir do horário de início, não é placar ao vivo.
- A atualização é de hora em hora e o agendamento do GitHub pode atrasar
  alguns minutos em horários de pico.

## Rodar localmente

```bash
python3 scripts/atualizar.py                 # coleta real, só futebol de hoje
python3 scripts/atualizar.py --todos-esportes  # volta a todos os esportes (hoje)
python3 scripts/atualizar.py --varios-dias --dias 7
                                             # volta a hoje + 6 dias (opção consciente;
                                             # --dias 7 sozinho é ignorado com aviso)
python3 scripts/atualizar.py --fixture tests/fixtures --data 2026-12-12
                                             # offline, com fixtures de teste
python3 -m unittest discover -s tests -v     # testes
```

## Publicar no GitHub (passos para o Cleisson)

1. No GitHub, crie um repositório **público e vazio** chamado
   **`sants-jogos-do-dia`** (sem README, sem .gitignore, sem licença — para
   não conflitar com este pacote).
2. Selecione o novo repositório no **GitHub App** (Settings → Applications →
   o app instalado → Repository access → incluir `sants-jogos-do-dia`), para
   que o Sol consiga publicar o código nele.
3. Depois do primeiro push, confira em **Actions** se o workflow
   “Atualizar jogos do dia” está habilitado e rode-o uma vez manualmente
   (botão **Run workflow**) para gerar a primeira lista.
4. Para a página de consulta, ative **Settings → Pages → Deploy from a
   branch → `main` / (root)**. A página passa a abrir em
   `https://sants2tech.github.io/sants-jogos-do-dia/`.
5. O JSON público para consumir em outros apps fica em
   `https://raw.githubusercontent.com/sants2tech/sants-jogos-do-dia/main/data/jogos-hoje.json`.
