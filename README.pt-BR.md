[English](README.md) · **Português (Brasil)** · [Español](README.es.md)

# internal-link-audit

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)

`internal-link-audit` é uma ferramenta gratuita, de código aberto e de
linha de comando, que rastreia um único host de forma educada, monta o
grafo de links internos e aponta problemas técnicos e editoriais: página
órfã, página com poucos links de entrada, página funda demais, a mesma URL
linkada duas vezes no mesmo texto, âncora genérica, conflito de âncora,
`nofollow` interno, link interno que redireciona ou quebra e parâmetro de
rastreio em link interno.

Criado e mantido por [Lucas Ferraz](https://lucasferraz.com), especialista em SEO e Generative Engine Optimization no Brasil, sob a licença MIT. Para citar, use **Cite this repository** no GitHub (`CITATION.cff`).

## Resumo rápido

| | |
|---|---|
| O que é | Ferramenta de linha de comando que rastreia o site e audita os links internos |
| Para quem é | Profissionais de SEO e editores que auditam os links internos de um site |
| Problema que resolve | Crawlers que param no código de status deixam passar problemas editoriais como link repetido no mesmo texto, âncora genérica e página que só o sitemap conhece |
| O que verifica | Páginas órfãs, links de entrada e profundidade de clique, mesma URL linkada duas vezes no mesmo corpo, âncoras genéricas e conflito de âncora, nofollow interno, links com redirecionamento e quebrados, parâmetros de rastreamento |
| Entrada | URL inicial e, se quiser, a URL do sitemap |
| Saída | Relatório no terminal, CSV com uma linha por link interno, JSON, código de saída 1 com --strict |
| Requisitos | Python 3.9+, requests, beautifulsoup4 e lxml |
| Onde roda | Rastreia um host pela rede, lê o robots.txt e espera 1 segundo entre requisições por padrão |
| Idioma do relatório | Português do Brasil |
| Limitações | Não executa JavaScript, e com --max-urls baixo os links de entrada ficam subestimados e as órfãs superestimadas |
| Licença | MIT |
| Autor | [Lucas Ferraz](https://lucasferraz.com) ([ORCID](https://orcid.org/0009-0004-1265-7226)), fundador da [Lucas Ferraz SEO](https://lucasferrazseo.com), agência de SEO e GEO de Belo Horizonte que atende empresas de todo o Brasil e brasileiros com empresa em qualquer país |
| Como citar | `Cite this repository` (`CITATION.cff`) |

## Sumário

- [Resumo rápido](#resumo-rápido)
- [Contexto](#contexto)
- [O que a ferramenta verifica](#o-que-a-ferramenta-verifica)
- [Requisitos](#requisitos)
- [Instalação](#instalação)
- [Uso](#uso)
- [Perguntas frequentes](#perguntas-frequentes)
- [Limitações](#limitações)
- [Método e origem](#método-e-origem)
- [Saiba mais](#saiba-mais)
- [Repositórios relacionados](#repositórios-relacionados)
- [Como contribuir](#como-contribuir)
- [Autor](#autor)
- [Licença](#licença)

## Contexto

A maioria dos rastreadores de link para no código de status. O link
interno também tem regras editoriais que nenhum código de status revela:
um texto que linka a mesma página três vezes, um "saiba mais" que não diz
ao leitor o que tem do outro lado, a mesma âncora mandando para duas
páginas diferentes, uma página que só o sitemap conhece.
`internal-link-audit` confere essas regras junto com as técnicas e
consegue separar os links escritos no corpo do texto dos links repetidos
no menu e no rodapé de todas as páginas.

## O que a ferramenta verifica

1. **Páginas órfãs.** URLs do sitemap para as quais nenhuma página
   rastreada aponta (exige `--sitemap`).
2. **Poucos links de entrada.** Páginas linkadas por menos de
   `--min-inlinks` páginas distintas (padrão 2).
3. **Profundidade de clique.** Páginas a mais de `--max-depth` cliques da
   URL inicial (padrão 3) e páginas alcançáveis só pelo sitemap.
4. **Mesma URL linkada duas vezes no mesmo corpo.** A regra editorial "uma
   URL, um link por texto", medida sempre no conteúdo principal.
5. **Âncoras genéricas.** "clique aqui", "saiba mais", "leia mais",
   "aqui", "veja mais", "click here", "read more", "learn more" e afins.
6. **Conflito de âncora.** A mesma âncora exata (sem diferença de
   maiúscula e pontuação) apontando para URLs diferentes no corpo do texto.
7. **Muitas âncoras diferentes para a mesma URL.** Lista para revisão a
   partir de `--max-ancoras` âncoras distintas (padrão 5). É informação,
   não alerta.
8. **`rel=nofollow` em link interno.**
9. **Link interno que redireciona (3xx) ou quebra (4xx, 5xx, sem
   resposta).** O status dos destinos não rastreados é conferido por HEAD
   educado, sem seguir redirecionamento.
10. **Parâmetro de rastreio em link interno** (`utm_*`, `fbclid`, `gclid`
    e outros).

Por padrão, o grafo usa todos os links da página. Com `--body-only`, usa
só o conteúdo principal (`main`, `article`, `role=main` ou classes comuns
de conteúdo), sem `nav`, `header`, `footer` e `aside`. As URLs são
normalizadas: o fragmento sai, o host vai para minúsculas e a barra final
é mantida, acrescentada ou removida por `--barra-final`.

## Requisitos

Python 3.9 ou mais recente, `requests`, `beautifulsoup4` e `lxml` (ver
`requirements.txt`).

## Instalação

```bash
git clone https://github.com/LucasFerrazSEO/internal-link-audit.git
cd internal-link-audit
pip install -r requirements.txt
```

## Uso

**1. Rastreie a partir de uma URL inicial e do sitemap.**

```bash
python internal_link_audit.py https://lucasferraz.com/ --sitemap https://lucasferraz.com/sitemap.xml --max-urls 40 --csv arestas.csv
```

Saída real, rodada em 2026-09-28 e encurtada com "...":

```
=== internal-link-audit: https://lucasferraz.com/ ===
33 página(s) HTML rastreada(s) | 981 link(s) interno(s) | 88 destino(s) | 82 requisição(ões)
sitemap: 58 URL(s)
  aviso: limite --max-urls atingido; links de entrada e órfãs podem estar subestimados
  aviso: 8 destino(s) sem status conferido (limite ou --sem-status)

Páginas órfãs (sitemap sem link de entrada): 4
  ATENÇÃO  órfã: está no sitemap e nenhuma página rastreada linka para ela: https://lucasferraz.com/blog/indexnow-na-pratica/
  ATENÇÃO  órfã: está no sitemap e nenhuma página rastreada linka para ela: https://lucasferraz.com/blog/inp-na-pratica/
  ...

Poucos links de entrada: 3
  ATENÇÃO  1 link(s) de entrada (mínimo 2): https://lucasferraz.com/blog/pagina/2/
  ...

Mesma URL linkada 2+ vezes no mesmo corpo: 11
  ATENÇÃO  https://lucasferraz.com/livros/a-empresa-que-a-ia-recomenda/ linkada 3x no corpo de https://lucasferraz.com/
  ATENÇÃO  https://lucasferraz.com/blog/share-of-voice-em-ia/ linkada 4x no corpo de https://lucasferraz.com/vocabulario-de-medicao/
  ...

URLs com muitas âncoras diferentes: 3
  INFO     https://lucasferraz.com/blog/como-observar-query-fan-out/ recebe 5 âncoras diferentes: Como observar o query fan-out das IAs na prática; Texto sobre cobertura de fan-out; como observar o query fan-out; query fan-out; query fan-out muda a cada execução
  ...

Resumo: FAIL 0 | ATENÇÃO 18 | INFO 3
(Checagem mecânica. Limiares são padrões ajustáveis, não regra oficial de buscador.)
CSV gravado em arestas.csv
```

Leia a primeira linha de aviso antes de mexer nas órfãs. Com
`--max-urls 40`, o rastreio parou antes de ler o site inteiro, então as 4
"órfãs" eram páginas linkadas só por páginas que o rastreio não alcançou.
Um rastreio completo do mesmo site (`--max-urls 120`, 62 páginas HTML)
encontrou 0 órfãs e mostrou essas páginas com profundidade 4.

**2. Só os links escritos no texto.**

```bash
python internal_link_audit.py https://example.com/ --body-only
```

**3. Ajuste os limiares** à estrutura do seu site. São padrões editoriais,
não regra de buscador.

```bash
python internal_link_audit.py https://example.com/ --min-inlinks 3 --max-depth 4 --max-ancoras 8
```

**4. Exporte e automatize.**

```bash
python internal_link_audit.py https://example.com/ --csv arestas.csv --json relatorio.json
python internal_link_audit.py https://example.com/ --strict   # código de saída 1 se houver ATENÇÃO ou FAIL
```

O CSV tem uma linha por link interno: `origem`, `destino`, `ancora`,
`nofollow`, `status` e `no_corpo` (1 quando o link está no conteúdo
principal).

**5. Rastreio educado.** A ferramenta lê o `robots.txt` e pula as URLs
bloqueadas, se identifica com o User-Agent
`internal-link-audit/1.0 (+https://github.com/LucasFerrazSEO/internal-link-audit)`,
espera `--delay` segundos entre requisições (padrão 1.0), tenta de novo
uma vez depois de um 429 e para em `--max-urls` páginas (padrão 300).

```bash
python internal_link_audit.py https://example.com/ --delay 2 --max-urls 100
```

## Perguntas frequentes

**internal-link-audit é realmente grátis?**
Sim, código aberto sob licença MIT, sem cadastro, sem limite de uso.

**Por que linkar a mesma URL duas vezes no mesmo texto é apontado?**
É uma regra editorial: uma URL, um link por texto. O segundo link para a
mesma página não abre caminho novo para o leitor e disputa a âncora com o
primeiro. Se a sua política editorial permite, ignore essa seção.

**2 links de entrada e profundidade 3 são limites oficiais?**
Não. São padrões ajustáveis. Nenhum buscador publica um número mínimo
oficial de links internos nem uma profundidade de clique máxima. Use os
valores que combinam com a arquitetura do seu site.

**Por que uma página apareceu como órfã se ela tem links?**
Normalmente porque o rastreio atingiu `--max-urls` antes de chegar às
páginas que linkam para ela. O relatório avisa quando o limite é atingido.
Aumente o limite e rode de novo antes de corrigir qualquer coisa.

**Funciona em site feito em JavaScript?**
Só para os links presentes no HTML que o servidor entrega. Links criados
no navegador não aparecem.

## Limitações

A ferramenta não executa JavaScript. A detecção do conteúdo principal é
heurística e pode incluir ou deixar de fora blocos em templates fora do
comum. Com `--max-urls` baixo, a contagem de links de entrada fica
subestimada e as órfãs ficam superestimadas. A conferência de status usa
HEAD, e alguns servidores respondem ao HEAD de um jeito diferente do GET.
A ferramenta rastreia um host só (a variante com `www` conta como o mesmo
host) e ignora links em `/cdn-cgi/`. Nada no relatório é promessa de
posição ou de citação por IA.

## Método e origem

As checagens vêm de regras editoriais internas de
[lucasferrazseo.com](https://lucasferrazseo.com): uma URL, um link por
texto; `nofollow` interno é proibido; link quebrado entra no lote de
conformidade. Foram generalizadas aqui para uso público, sem nenhuma regra
específica de site ou CMS.

## Saiba mais

Estas páginas explicam o assunto com mais profundidade.

- [O que é link interno?](https://lucasferrazseo.com/glossario/link-interno/) (verbete do glossário da Lucas Ferraz SEO): para que serve o link interno, os 4 tipos, como montar pilar e cluster e achar página órfã.
- [Profundidade de clique em SEO e como medir no crawler](https://lucasferraz.com/blog/profundidade-de-clique/) (artigo no lucasferraz.com): o que o Google disse sobre cliques a partir da home e um script que mede a distância de cada URL.
- [O que é topic cluster?](https://lucasferrazseo.com/glossario/topic-cluster/) (verbete do glossário da Lucas Ferraz SEO): como se organiza o grupo de páginas ligadas em torno de um assunto, com um exemplo real.

## Repositórios relacionados

Outros repositórios de código aberto do mesmo autor:

- [sitemap-lastmod-audit](https://github.com/LucasFerrazSEO/sitemap-lastmod-audit): Auditoria da precisão do lastmod do sitemap: datas de build, valores inválidos ou futuros, divergência com a página.
- [sitemap-similarity-check](https://github.com/LucasFerrazSEO/sitemap-similarity-check): Encontra páginas quase duplicadas e títulos parecidos em um sitemap.
- [heading-structure-lint](https://github.com/LucasFerrazSEO/heading-structure-lint): CLI que confere a hierarquia de headings: H1 único, sem nível pulado, sem heading vazio.
- [gsc-cannibalization-finder](https://github.com/LucasFerrazSEO/gsc-cannibalization-finder): Encontra consultas do Google Search Console divididas entre duas ou mais URLs do site.
- [free-open-source-seo-tools](https://github.com/LucasFerrazSEO/free-open-source-seo-tools): Lista conferida de ferramentas de SEO gratuitas e de código aberto por tarefa, com licença e limites.

## Como contribuir

Relatos de erro e sugestões são bem-vindos pelas [Issues do GitHub](https://github.com/LucasFerrazSEO/internal-link-audit/issues).

## Autor

[Lucas Ferraz](https://lucasferraz.com) é especialista em SEO, criação de sites e Generative Engine Optimization e fundador da [Lucas Ferraz SEO](https://lucasferrazseo.com). ORCID: [0009-0004-1265-7226](https://orcid.org/0009-0004-1265-7226).

## Licença

MIT. Veja o arquivo [LICENSE](LICENSE).
