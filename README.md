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
**Atualizado em 31/12/2026 às 12:26 (horário de Brasília)** · 21 jogos de futebol hoje

| Hora | Competição | Jogo | Canais |
|---|---|---|---|
| 00:00 | NBA – Jogos e transmissões desta quinta-feira (31/12) | Golden State Warriors x Houston Rockets | NBA League Pass, 📺 Onde assistir: NBA League Pass |
| 00:00 | NBA G LEAGUE | Memphis Hustle x Coachella Valley Lakers | Disney+ |
| 02:15 | Australiano | Central Coast Mariners x Melbourne City | YouTube A-Leagues, YouTube Aleagues |
| 05:00 | Australiano | Central Coast Mariners x Melbourne City | YouTube A-Leagues, YouTube Aleagues |
| 05:50 | Futebol | 101ª Corrida Internacional de São Silvestre | Globoplay, TV Gazeta, 📺 Onde assistir: Globo |
| 05:50 | Futebol | Cadeirantes; | Globo, Globoplay, TV Gazeta |
| 06:00 | Futebol | Elite feminina; | Globo, Globoplay, TV Gazeta |
| 06:10 | Futebol | Elite masculina. | Globo, Globoplay, TV Gazeta |
| 10:10 | Saudita | Al Ettifaq x Al Fayha | Canal GOAT, YouTube Canal GOAT, YouTube 📺 Onde assistir: Canal GOAT |
| 12:10 | Campeonato Saudita | Al Kholood x Al-Hazm | a confirmar |
| 14:00 | Campeonato Saudita | Al-Ittihad x Al Taawon | a confirmar |
| 14:00 | Saudita | Al Ittihad x Al Taawoun | sportv, Canal GOAT, YouTube Canal GOAT, 📺 Onde assistir: sportv |
| 15:00 | NBA – Jogos e transmissões desta quinta-feira (31/12) | Charlotte Hornets x San Antonio Spurs | NBA League Pass, 📺 Onde assistir: NBA League Pass |
| 17:00 | NBA – Jogos e transmissões desta quinta-feira (31/12) | Atlanta Hawks x Milwaukee Bucks | NBA League Pass, 📺 Onde assistir: NBA League Pass |
| 17:00 | NBA – Jogos e transmissões desta quinta-feira (31/12) | Cleveland Cavaliers x Los Angeles Clippers | NBA League Pass, 📺 Onde assistir: NBA League Pass |
| 17:00 | NBA – Jogos e transmissões desta quinta-feira (31/12) | Indiana Pacers x Orlando Magic | NBA League Pass, 📺 Onde assistir: NBA League Pass |
| 18:00 | NBA – Jogos e transmissões desta quinta-feira (31/12) | Minnesota Timberwolves x Denver Nuggets | Prime Video, 📺 Onde assistir: Prime Video |
| 20:00 | NBA – Jogos e transmissões desta quinta-feira (31/12) | Sacramento Kings x Brooklyn Nets | NBA League Pass, 📺 Onde assistir: NBA League Pass |
| 22:00 | NBA – Jogos e transmissões desta quinta-feira (31/12) | New Orleans Pelicans x Los Angeles Lakers | NBA League Pass, 📺 Onde assistir: NBA League Pass |
| 22:00 | NBA – Jogos e transmissões desta quinta-feira (31/12) | Oklahoma City Thunder x Miami Heat | NBA League Pass, 📺 Onde assistir: NBA League Pass |
| 23:00 | NBA – Jogos e transmissões desta quinta-feira (31/12) | Phoenix Suns x New York Knicks | NBA League Pass, 📺 Onde assistir: NBA League Pass |

Fontes desta coleta: Antenados na TV e Streaming, Auvaro Maia, OddsFutebol, OndeAssistir. Programação sujeita a alterações pelas emissoras.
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
