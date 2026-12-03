**English** · [Português (Brasil)](README.pt-BR.md) · [Español](README.es.md)

# internal-link-audit

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)

`internal-link-audit` is a free, open source command-line tool that crawls
a single host politely, builds the internal link graph and reports both
technical and editorial problems: orphan pages, pages with few inbound
links, deep pages, the same URL linked twice in one text, generic anchors,
anchor conflicts, internal `nofollow`, redirecting and broken internal
links, and tracking parameters on internal links.

Created and maintained by [Lucas Ferraz](https://lucasferraz.com), SEO and Generative Engine Optimization specialist in Brazil, under the MIT license. To cite it, use **Cite this repository** on GitHub (`CITATION.cff`).

The tool prints its report in Brazilian Portuguese.

## At a glance

| | |
|---|---|
| What it is | Command-line internal link audit crawler |
| Who it is for | SEO professionals and editors who audit the internal linking of a site |
| Problem it solves | Crawlers that stop at status codes miss editorial problems such as repeated links in one text, generic anchors and pages only the sitemap knows |
| What it checks | Orphan pages, inbound links and click depth, same URL linked twice in one body, generic anchors and anchor conflicts, internal nofollow, redirecting and broken links, tracking parameters |
| Input | Start URL, optionally the sitemap URL |
| Output | Terminal report, CSV with one row per internal link, JSON, exit code 1 with --strict |
| Requirements | Python 3.9+, requests, beautifulsoup4 and lxml |
| Runs on | Crawls one host over the network, reads robots.txt, waits 1 second between requests by default |
| Report language | Brazilian Portuguese |
| Limitations | It does not execute JavaScript, and a low --max-urls underestimates inbound links and overestimates orphans |
| License | MIT |
| Author | [Lucas Ferraz](https://lucasferraz.com) ([ORCID](https://orcid.org/0009-0004-1265-7226)), founder of [Lucas Ferraz SEO](https://lucasferrazseo.com), an SEO and GEO agency based in Belo Horizonte, Brazil, that serves companies across Brazil and Brazilians with a business in any country |
| How to cite | `Cite this repository` (`CITATION.cff`) |

## Contents

- [At a glance](#at-a-glance)
- [Background](#background)
- [What it checks](#what-it-checks)
- [Requirements](#requirements)
- [Installation](#installation)
- [Usage](#usage)
- [FAQ](#faq)
- [Limitations](#limitations)
- [Methodology](#methodology)
- [Learn more](#learn-more)
- [Related repositories](#related-repositories)
- [Contributing](#contributing)
- [Author](#author)
- [License](#license)

## Background

Most link crawlers stop at status codes. Internal linking also has
editorial rules that no status code reveals: a text that links the same
page three times, a "read more" that tells nobody what is on the other
side, the same anchor sending readers to two different pages, a page that
only the sitemap knows about. `internal-link-audit` checks those rules
together with the technical ones, and it can separate the links written
in the body of the text from the links repeated in the menu and footer
of every page.

## What it checks

1. **Orphan pages.** URLs listed in the sitemap that no crawled page links
   to (requires `--sitemap`).
2. **Few inbound links.** Pages linked from fewer than `--min-inlinks`
   distinct pages (default 2).
3. **Click depth.** Pages more than `--max-depth` clicks away from the
   start URL (default 3), and pages reachable only through the sitemap.
4. **Same URL linked twice in one body.** The editorial rule "one URL, one
   link per text", always measured on the main content.
5. **Generic anchors.** "clique aqui", "saiba mais", "leia mais", "aqui",
   "veja mais", "click here", "read more", "learn more" and similar.
6. **Anchor conflict.** The same exact anchor (case and punctuation
   ignored) pointing to different URLs in body text.
7. **Many different anchors for one URL.** Listed for review from
   `--max-ancoras` distinct anchors (default 5). This is information, not a
   warning.
8. **Internal `rel=nofollow`.**
9. **Redirecting (3xx) and broken (4xx, 5xx, no answer) internal links.**
   Status of non-crawled destinations is checked with a polite HEAD
   request, without following redirects.
10. **Tracking parameters on internal links** (`utm_*`, `fbclid`, `gclid`
    and others).

By default the graph uses every link on the page. With `--body-only` it
uses only the main content (`main`, `article`, `role=main` or common
content classes), with `nav`, `header`, `footer` and `aside` removed. URLs
are normalized: the fragment is dropped, host is lowercased, and the
trailing slash is kept, added or removed with `--barra-final`.

## Requirements

Python 3.9 or newer, `requests`, `beautifulsoup4` and `lxml` (see
`requirements.txt`).

## Installation

```bash
git clone https://github.com/LucasFerrazSEO/internal-link-audit.git
cd internal-link-audit
pip install -r requirements.txt
```

## Usage

**1. Crawl from a start URL and the sitemap.**

```bash
python internal_link_audit.py https://lucasferraz.com/ --sitemap https://lucasferraz.com/sitemap.xml --max-urls 40 --csv arestas.csv
```

A real output, run on 2026-09-28 and shortened with "...":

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

Read the first warning line before acting on orphans. With `--max-urls 40`
the crawl stopped before the whole site was read, so the 4 "orphans" were
pages linked only from pages the crawl never reached. A complete crawl of
the same site (`--max-urls 120`, 62 HTML pages) found 0 orphans and
reported those pages as depth 4 instead.

**2. Only the links written in the text.**

```bash
python internal_link_audit.py https://example.com/ --body-only
```

**3. Adjust the thresholds** to your site's structure. They are editorial
defaults, not a search engine rule.

```bash
python internal_link_audit.py https://example.com/ --min-inlinks 3 --max-depth 4 --max-ancoras 8
```

**4. Export and automate.**

```bash
python internal_link_audit.py https://example.com/ --csv arestas.csv --json relatorio.json
python internal_link_audit.py https://example.com/ --strict   # exit code 1 on ATENÇÃO or FAIL
```

The CSV has one row per internal link: `origem`, `destino`, `ancora`,
`nofollow`, `status` and `no_corpo` (1 when the link is in the main
content).

**5. Crawl politely.** The tool reads `robots.txt` and skips blocked URLs,
identifies itself with the User-Agent
`internal-link-audit/1.0 (+https://github.com/LucasFerrazSEO/internal-link-audit)`,
waits `--delay` seconds between requests (default 1.0), retries a 429 once
after waiting and stops at `--max-urls` pages (default 300).

```bash
python internal_link_audit.py https://example.com/ --delay 2 --max-urls 100
```

## FAQ

**Is internal-link-audit free?**
Yes. It is open source under the MIT license, with no sign-up and no usage
limit.

**Why is linking the same URL twice in one text flagged?**
It is an editorial rule: one URL, one link per text. A second link to the
same page adds no new path for the reader and competes with the first one
for the anchor. If your editorial policy allows it, ignore that section.

**Are 2 inbound links and depth 3 official limits?**
No. They are adjustable defaults. There is no official minimum number of
internal links or maximum click depth published by a search engine. Set
the values that match your site's architecture.

**Why did a page show up as an orphan when it has links?**
Usually because the crawl hit `--max-urls` before reaching the pages that
link to it. The report warns when the limit is hit. Raise the limit and
run again before fixing anything.

**Does it work on JavaScript sites?**
Only for links present in the HTML the server returns. Links created in
the browser are not seen.

## Limitations

The tool does not execute JavaScript. Main content detection is heuristic
and may include or miss blocks on unusual templates. With a low
`--max-urls`, inbound counts are underestimated and orphans are
overestimated. Status checks use HEAD, and some servers answer HEAD
differently from GET. The tool crawls one host only (the `www` variant is
treated as the same host) and ignores links under `/cdn-cgi/`. Nothing in
the report is a promise of rankings or AI citations.

## Methodology

The checks come from internal editorial rules of
[lucasferrazseo.com](https://lucasferrazseo.com): one URL, one link per
text; internal `nofollow` is not allowed; a broken link goes into the
compliance batch. They are generalized here for public use, with no
site-specific or CMS-specific rules.

## Learn more

These pages explain the subject in more depth. They are written in Brazilian Portuguese.

- [O que é link interno?](https://lucasferrazseo.com/glossario/link-interno/) (glossary entry, Lucas Ferraz SEO): what internal links are for, the four types, how to build pillar and cluster and how to find orphan pages.
- [Profundidade de clique em SEO e como medir no crawler](https://lucasferraz.com/blog/profundidade-de-clique/) (article on lucasferraz.com): what Google has said about clicks from the home page and a script that measures the distance of each URL.
- [O que é topic cluster?](https://lucasferrazseo.com/glossario/topic-cluster/) (glossary entry, Lucas Ferraz SEO): how a group of pages linked around one subject is organized, with a real example.

## Related repositories

Other open source repositories by the same author:

- [sitemap-lastmod-audit](https://github.com/LucasFerrazSEO/sitemap-lastmod-audit): Audit of sitemap lastmod accuracy: build-time dates, invalid or future values, live date mismatches.
- [sitemap-similarity-check](https://github.com/LucasFerrazSEO/sitemap-similarity-check): Finds near-duplicate pages and similar titles across a sitemap.
- [heading-structure-lint](https://github.com/LucasFerrazSEO/heading-structure-lint): CLI that checks heading hierarchy: single H1, no skipped levels, empty headings.
- [gsc-cannibalization-finder](https://github.com/LucasFerrazSEO/gsc-cannibalization-finder): Finds Google Search Console queries split across two or more URLs of a site.
- [free-open-source-seo-tools](https://github.com/LucasFerrazSEO/free-open-source-seo-tools): Verified list of free and open source SEO tools by task, with license and limits.

## Contributing

Bug reports and suggestions are welcome through [GitHub Issues](https://github.com/LucasFerrazSEO/internal-link-audit/issues).

## Author

[Lucas Ferraz](https://lucasferraz.com) is an SEO, website development and Generative Engine Optimization specialist and the founder of [Lucas Ferraz SEO](https://lucasferrazseo.com). ORCID: [0009-0004-1265-7226](https://orcid.org/0009-0004-1265-7226).

## License

MIT. See [LICENSE](LICENSE).
