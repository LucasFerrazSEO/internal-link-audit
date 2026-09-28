#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
internal-link-audit — auditoria de links internos por crawl educado de um
único host, com regras editoriais além das técnicas.

O QUE FAZ
    Rastreia um site a partir de uma URL inicial ou de um sitemap, só no mesmo
    host, e monta o grafo de links internos (da página inteira ou, com
    --body-only, só do conteúdo principal, sem nav/header/footer/aside).
    Depois aponta:

    - páginas órfãs: estão no sitemap e nenhuma página rastreada linka para
      elas (exige --sitemap);
    - páginas com poucos links de entrada (--min-inlinks, padrão 2) e
      profundidade de clique acima de --max-depth (padrão 3) a partir da
      inicial;
    - a mesma URL linkada 2 ou mais vezes no mesmo corpo de texto (regra
      editorial "uma URL, um link por texto");
    - âncora genérica ("clique aqui", "saiba mais", "read more"...), a mesma
      âncora exata apontando para URLs diferentes (conflito de âncora) e URL
      que recebe muitas âncoras diferentes (lista, para revisão);
    - link interno com rel=nofollow;
    - link interno que redireciona (3xx) ou quebra (4xx/5xx), com o status
      conferido por HEAD educado;
    - link interno com parâmetro de rastreio (utm_ e afins).

MÉTODO
    Nasceu de regras internas de lucasferrazseo.com: uma URL, um link por
    texto; nofollow interno proibido; link quebrado entra no lote de
    conformidade. Generalizado para uso público, sem regra específica de site
    ou CMS. Crawl em largura (BFS), respeitando robots.txt, com User-Agent
    identificável, intervalo entre requisições e limite de URLs.

USO
    python internal_link_audit.py https://example.com/
    python internal_link_audit.py https://example.com/ --sitemap https://example.com/sitemap.xml
    python internal_link_audit.py --sitemap https://example.com/sitemap.xml --body-only
    python internal_link_audit.py https://example.com/ --max-urls 100 --delay 2
    python internal_link_audit.py https://example.com/ --csv arestas.csv --json relatorio.json
    python internal_link_audit.py https://example.com/ --strict   # saída 1 se houver ATENÇÃO/FAIL

LIMITAÇÕES
    Não executa JavaScript: link criado no navegador não entra no grafo. A
    detecção do conteúdo principal é heurística (main, article, role=main,
    classes comuns de conteúdo). Com --max-urls baixo, parte do site fica de
    fora e o número de links de entrada e as órfãs ficam subestimados. Nada
    aqui garante posição no Google ou citação por IA.

Autor: Lucas Ferraz (lucasferraz.com). Dependências: requests, beautifulsoup4, lxml
(ver requirements.txt).
Licença: MIT.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
import xml.etree.ElementTree as ET
from collections import defaultdict, deque
from urllib.parse import parse_qsl, urldefrag, urljoin, urlparse, urlunparse
from urllib.robotparser import RobotFileParser

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:  # pragma: no cover
    print("Faltam dependências. Rode: pip install -r requirements.txt", file=sys.stderr)
    sys.exit(2)

NOME = "internal-link-audit"
UA = f"{NOME}/1.0 (+https://github.com/LucasFerrazSEO/{NOME})"

ANCORAS_GENERICAS = {
    "clique aqui", "saiba mais", "leia mais", "aqui", "veja mais", "confira",
    "acesse", "clique", "mais", "ver mais", "continue lendo", "leia o artigo",
    "click here", "read more", "learn more", "here", "more", "this", "link",
    "continue reading", "see more",
}
PARAMS_RASTREIO = re.compile(
    r"^(utm_[a-z]+|fbclid|gclid|gbraid|wbraid|msclkid|dclid|igshid|mc_cid|mc_eid|_hsenc|_hsmi|yclid)$", re.I)
EXT_NAO_HTML = re.compile(
    r"\.(jpe?g|png|gif|webp|avif|svg|ico|pdf|zip|rar|gz|mp4|mp3|webm|css|js|json|xml|txt|docx?|xlsx?|pptx?|woff2?|ttf)$",
    re.I)
SELETORES_CORPO = ("main", "article", "[role=main]", ".entry-content", ".post-content",
                   ".article-content", "#content", ".content")
REMOVER_NO_CORPO = ("nav", "header", "footer", "aside", "[role=navigation]", "[role=banner]",
                    "[role=contentinfo]", "[role=complementary]", "script", "style", "noscript", "template")


# --------------------------------------------------------------------------- rede
class Rede:
    def __init__(self, delay: float, timeout: float):
        self.delay = max(0.0, delay)
        self.timeout = timeout
        self.sessao = requests.Session()
        self.sessao.headers.update({"User-Agent": UA})
        self._ultima = 0.0
        self.requisicoes = 0
        self.eventos_429: list[str] = []

    def pede(self, metodo: str, url: str, **kw) -> requests.Response:
        kw.setdefault("timeout", self.timeout)
        for tentativa in range(2):
            falta = self.delay - (time.monotonic() - self._ultima)
            if falta > 0:
                time.sleep(falta)
            self._ultima = time.monotonic()
            self.requisicoes += 1
            resp = self.sessao.request(metodo, url, **kw)
            if resp.status_code == 429:
                if tentativa == 0:
                    espera = resp.headers.get("Retry-After", "")
                    time.sleep(min(max(int(espera) if espera.isdigit() else 10, 1), 60))
                    continue
                self.eventos_429.append(url)
            return resp
        return resp


# ------------------------------------------------------------------ URLs
def host_de(url: str) -> str:
    h = (urlparse(url).hostname or "").lower()
    return h[4:] if h.startswith("www.") else h


def normaliza(url: str, barra: str) -> str:
    url, _ = urldefrag(url.strip())
    p = urlparse(url)
    esquema = p.scheme.lower()
    host = (p.hostname or "").lower()
    porta = p.port
    netloc = host if not porta or (esquema, porta) in (("http", 80), ("https", 443)) else f"{host}:{porta}"
    caminho = p.path or "/"
    ultimo = caminho.rsplit("/", 1)[-1]
    if caminho != "/" and "." not in ultimo:
        if barra == "add" and not caminho.endswith("/"):
            caminho += "/"
        elif barra == "remove":
            caminho = caminho.rstrip("/") or "/"
    return urlunparse((esquema, netloc, caminho, "", p.query, ""))


def tem_rastreio(url: str) -> list[str]:
    return [k for k, _ in parse_qsl(urlparse(url).query, keep_blank_values=True) if PARAMS_RASTREIO.match(k)]


def texto_ancora(a) -> str:
    texto = " ".join(a.get_text(" ", strip=True).split())
    if texto:
        return texto
    img = a.find("img", alt=True)
    if img and img.get("alt", "").strip():
        return f"[img] {img['alt'].strip()}"
    for attr in ("aria-label", "title"):
        if a.get(attr, "").strip():
            return f"[{attr}] {a[attr].strip()}"
    return "(sem texto)"


def chave_ancora(texto: str) -> str:
    return " ".join(re.sub(r"[^\w\s]", " ", texto.casefold()).split())


# ------------------------------------------------------------------ HTML
def escolhe_parser() -> str:
    try:
        BeautifulSoup("<i></i>", "lxml")
        return "lxml"
    except Exception:  # noqa: BLE001
        return "html.parser"


PARSER = escolhe_parser()


def conteudo_principal(soup: BeautifulSoup):
    """Cópia do conteúdo principal sem nav/header/footer/aside."""
    copia = BeautifulSoup(str(soup), PARSER)
    for sel in REMOVER_NO_CORPO:
        for el in copia.select(sel):
            el.decompose()
    for sel in SELETORES_CORPO:
        el = copia.select_one(sel)
        if el and el.find("a"):
            return el
    return copia.body or copia


def links_de(raiz, base: str, barra: str) -> list[dict]:
    saida = []
    for a in raiz.find_all("a", href=True):
        href = a["href"].strip()
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:", "data:", "sms:", "whatsapp:")):
            continue
        absoluto = urljoin(base, href)
        if urlparse(absoluto).scheme not in ("http", "https"):
            continue
        if urlparse(absoluto).path.startswith("/cdn-cgi/"):
            continue  # ofuscação de e-mail e utilitários da Cloudflare, não são páginas
        rel = a.get("rel") or []
        rel = rel if isinstance(rel, list) else str(rel).split()
        saida.append({
            "href": absoluto, "destino": normaliza(absoluto, barra), "ancora": texto_ancora(a),
            "nofollow": "nofollow" in [r.lower() for r in rel],
        })
    return saida


# ------------------------------------------------------------------ sitemap
def le_sitemap(url: str, rede: Rede, limite: int, profundidade: int = 0) -> tuple[list[str], list[str]]:
    urls, erros = [], []
    try:
        resp = rede.pede("GET", url)
    except requests.RequestException as exc:
        return urls, [f"sitemap {url}: {exc.__class__.__name__}"]
    if resp.status_code != 200:
        return urls, [f"sitemap {url}: HTTP {resp.status_code}"]
    try:
        raiz = ET.fromstring(resp.content)
    except ET.ParseError as exc:
        return urls, [f"sitemap {url}: XML inválido ({exc})"]
    locs = [el.text.strip() for el in raiz.iter() if el.tag.endswith("loc") and el.text]
    if raiz.tag.endswith("sitemapindex"):
        if profundidade >= 2:
            return urls, [f"sitemap {url}: índice aninhado demais, ignorado"]
        for filho in locs:
            if len(urls) >= limite:
                break
            u, e = le_sitemap(filho, rede, limite - len(urls), profundidade + 1)
            urls += u
            erros += e
    else:
        urls = locs[:limite]
    return urls, erros


# ------------------------------------------------------------------ crawl
def audita(args) -> dict:
    rede = Rede(args.delay, args.timeout)
    barra = args.barra_final
    erros_gerais: list[str] = []

    sitemap_urls: list[str] = []
    if args.sitemap:
        brutas, erros = le_sitemap(args.sitemap, rede, 50000)
        erros_gerais += erros
        sitemap_urls = list(dict.fromkeys(normaliza(u, barra) for u in brutas))

    inicio = args.url or (f"{urlparse(args.sitemap).scheme}://{urlparse(args.sitemap).netloc}/")
    inicio = normaliza(inicio, barra)
    host = host_de(inicio)

    robots = RobotFileParser()
    robots_url = f"{urlparse(inicio).scheme}://{urlparse(inicio).netloc}/robots.txt"
    try:
        r = rede.pede("GET", robots_url)
        robots.parse(r.text.splitlines() if r.status_code == 200 else [])
    except requests.RequestException:
        robots.parse([])

    interno = lambda u: host_de(u) == host  # noqa: E731

    fila = deque([(inicio, 0)])
    profundidade = {inicio: 0}
    paginas: dict[str, dict] = {}   # URL pedida -> dados
    status: dict[str, int | str] = {}
    redireciona_para: dict[str, str] = {}
    bloqueadas_robots: list[str] = []
    arestas: list[dict] = []
    sitemap_pendentes = deque(u for u in sitemap_urls if interno(u))

    while len(paginas) < args.max_urls and (fila or sitemap_pendentes):
        if fila:
            url, prof = fila.popleft()
        else:
            url = sitemap_pendentes.popleft()
            if url in paginas:
                continue
            prof = None
        if url in paginas:
            continue
        if EXT_NAO_HTML.search(urlparse(url).path):
            continue
        if not robots.can_fetch(UA, url):
            bloqueadas_robots.append(url)
            paginas[url] = {"url": url, "status": "robots", "profundidade": prof, "html": False}
            continue
        try:
            resp = rede.pede("GET", url, allow_redirects=True, stream=True)
        except requests.RequestException as exc:
            status[url] = exc.__class__.__name__
            paginas[url] = {"url": url, "status": status[url], "profundidade": prof, "html": False}
            continue
        primeiro = resp.history[0].status_code if resp.history else resp.status_code
        status[url] = primeiro
        final = normaliza(resp.url, barra)
        if resp.history and final != url:
            redireciona_para[url] = final
        tipo = resp.headers.get("Content-Type", "")
        pag = {"url": url, "status": primeiro, "status_final": resp.status_code, "final": final,
               "profundidade": prof, "html": False, "links_corpo": 0, "links_total": 0}
        paginas[url] = pag
        if resp.status_code != 200 or "html" not in tipo.lower() or not interno(final):
            resp.close()
            continue
        html = resp.text
        pag["html"] = True
        soup = BeautifulSoup(html, PARSER)
        base_tag = soup.find("base", href=True)
        base = urljoin(resp.url, base_tag["href"]) if base_tag else resp.url
        canonical = soup.find("link", rel=lambda v: v and "canonical" in (v if isinstance(v, list) else [v]))
        pag["canonical"] = canonical.get("href", "") if canonical else ""
        todos = links_de(soup, base, barra)
        corpo = links_de(conteudo_principal(soup), base, barra)
        chaves_corpo = defaultdict(int)
        for l in corpo:
            chaves_corpo[(l["destino"], l["ancora"])] += 1
        usados = corpo if args.body_only else todos
        restante = dict(chaves_corpo)
        for l in usados:
            if not interno(l["destino"]):
                continue
            k = (l["destino"], l["ancora"])
            no_corpo = restante.get(k, 0) > 0
            if no_corpo:
                restante[k] -= 1
            arestas.append({"origem": final, "destino": l["destino"], "ancora": l["ancora"],
                            "nofollow": l["nofollow"], "no_corpo": no_corpo, "href": l["href"]})
            if l["destino"] not in profundidade and prof is not None:
                profundidade[l["destino"]] = prof + 1
                fila.append((l["destino"], prof + 1))
        pag["links_total"] = sum(1 for l in todos if interno(l["destino"]))
        pag["links_corpo"] = sum(1 for l in corpo if interno(l["destino"]))
        pag["repetidos_corpo"] = {}
        contagem = defaultdict(int)
        for l in corpo:
            if interno(l["destino"]) and l["destino"] != final:
                contagem[l["destino"]] += 1
        pag["repetidos_corpo"] = {d: n for d, n in contagem.items() if n > 1}
        if final != url and final not in paginas:
            paginas[final] = dict(pag, url=final, status=200)
            status[final] = 200

    # Status dos destinos que não foram rastreados (HEAD educado, sem seguir redirecionamento).
    destinos = list(dict.fromkeys(a["destino"] for a in arestas))
    sem_status = [d for d in destinos if d not in status]
    checados = 0
    for d in sem_status:
        if args.sem_status or checados >= args.max_urls:
            break
        if not robots.can_fetch(UA, d):
            status[d] = "robots"
            continue
        checados += 1
        try:
            r = rede.pede("HEAD", d, allow_redirects=False)
            if r.status_code in (405, 501):
                r = rede.pede("GET", d, allow_redirects=False, stream=True)
                r.close()
            status[d] = r.status_code
            if 300 <= r.status_code < 400 and r.headers.get("Location"):
                redireciona_para[d] = normaliza(urljoin(d, r.headers["Location"]), barra)
        except requests.RequestException as exc:
            status[d] = exc.__class__.__name__
    for a in arestas:
        a["status"] = status.get(a["destino"], "")

    inicio = redireciona_para.get(inicio, inicio)
    return {"inicio": inicio, "host": host, "paginas": paginas, "arestas": arestas, "status": status,
            "redireciona_para": redireciona_para, "sitemap": sitemap_urls, "erros": erros_gerais,
            "robots": bloqueadas_robots, "requisicoes": rede.requisicoes, "eventos_429": rede.eventos_429,
            "nao_checados": max(0, len(sem_status) - checados) if not args.sem_status else len(sem_status),
            "limite_atingido": len(paginas) >= args.max_urls}


# ------------------------------------------------------------------ análise
def analisa(res: dict, args) -> list[dict]:
    achados: list[dict] = []

    def add(nivel, regra, msg, **extra):
        achados.append({"nivel": nivel, "regra": regra, "mensagem": msg, **extra})

    paginas_html = {u: p for u, p in res["paginas"].items() if p.get("html") and p.get("final", u) == u}
    arestas = res["arestas"]
    entrada = defaultdict(set)
    for a in arestas:
        if a["origem"] != a["destino"]:
            entrada[a["destino"]].add(a["origem"])

    # Órfãs do sitemap.
    if res["sitemap"]:
        for u in res["sitemap"]:
            if host_de(u) == res["host"] and u != res["inicio"] and not entrada.get(u):
                add("ATENÇÃO", "orfa", f"órfã: está no sitemap e nenhuma página rastreada linka para ela: {u}", url=u)

    # Poucos links de entrada e profundidade.
    for u, p in sorted(paginas_html.items()):
        if u == res["inicio"]:
            continue
        n = len(entrada.get(u, ()))
        if n < args.min_inlinks and not (res["sitemap"] and u in res["sitemap"] and n == 0):
            add("ATENÇÃO", "poucos_inlinks", f"{n} link(s) de entrada (mínimo {args.min_inlinks}): {u}", url=u, inlinks=n)
        prof = p.get("profundidade")
        if prof is None:
            add("ATENÇÃO", "profundidade", f"inalcançável por link a partir da inicial (só no sitemap): {u}", url=u)
        elif prof > args.max_depth:
            add("ATENÇÃO", "profundidade", f"profundidade {prof} (máximo {args.max_depth}): {u}", url=u, profundidade=prof)

    # Mesma URL linkada 2+ vezes no mesmo corpo.
    for u, p in sorted(paginas_html.items()):
        for d, n in sorted(p.get("repetidos_corpo", {}).items()):
            add("ATENÇÃO", "link_repetido", f"{d} linkada {n}x no corpo de {u}", url=u, destino=d, vezes=n)

    # Âncoras genéricas, conflitos e variedade.
    genericas = defaultdict(set)
    por_ancora = defaultdict(set)
    por_destino = defaultdict(set)
    for a in arestas:
        k = chave_ancora(a["ancora"])
        if k in ANCORAS_GENERICAS:
            genericas[(a["ancora"], a["destino"])].add(a["origem"])
        elif a["no_corpo"] and a["ancora"] != "(sem texto)" and not a["ancora"].startswith("["):
            por_ancora[k].add(a["destino"])
        if a["ancora"] != "(sem texto)":
            por_destino[a["destino"]].add(a["ancora"].strip())
    for (ancora, destino), origens in sorted(genericas.items()):
        add("ATENÇÃO", "ancora_generica", f'âncora genérica "{ancora}" -> {destino} (em {len(origens)} página(s))',
            ancora=ancora, destino=destino, origens=sorted(origens))
    for k, destinos in sorted(por_ancora.items()):
        if len(destinos) > 1:
            add("ATENÇÃO", "conflito_ancora", f'âncora "{k}" aponta para {len(destinos)} URLs: {", ".join(sorted(destinos))}',
                ancora=k, destinos=sorted(destinos))
    for d, ancoras in sorted(por_destino.items(), key=lambda x: -len(x[1])):
        if len(ancoras) >= args.max_ancoras:
            amostra = "; ".join(sorted(ancoras)[:6])
            add("INFO", "muitas_ancoras", f"{d} recebe {len(ancoras)} âncoras diferentes: {amostra}"
                + ("; ..." if len(ancoras) > 6 else ""), destino=d, ancoras=sorted(ancoras))

    # nofollow, rastreio, redirecionamento e quebra.
    vistos = set()
    for a in arestas:
        chave = (a["origem"], a["destino"])
        if a["nofollow"] and ("nf",) + chave not in vistos:
            vistos.add(("nf",) + chave)
            add("ATENÇÃO", "nofollow", f'rel=nofollow em link interno: {a["origem"]} -> {a["destino"]} ("{a["ancora"]}")',
                origem=a["origem"], destino=a["destino"])
        rastreio = tem_rastreio(a["destino"])
        if rastreio and ("utm",) + chave not in vistos:
            vistos.add(("utm",) + chave)
            add("ATENÇÃO", "rastreio", f'parâmetro de rastreio ({", ".join(rastreio)}): {a["origem"]} -> {a["destino"]}',
                origem=a["origem"], destino=a["destino"])
    por_status = defaultdict(set)
    for a in arestas:
        por_status[a["destino"]].add(a["origem"])
    for d, origens in sorted(por_status.items()):
        st = res["status"].get(d, "")
        n = len(origens)
        if isinstance(st, int) and 300 <= st < 400:
            alvo = res["redireciona_para"].get(d, "?")
            add("ATENÇÃO", "redireciona", f"{st} {d} -> {alvo} (linkada em {n} página(s))",
                destino=d, status=st, para=alvo, origens=sorted(origens))
        elif isinstance(st, int) and st >= 400:
            add("FAIL", "quebrado", f"{st} {d} (linkada em {n} página(s), ex.: {sorted(origens)[0]})",
                destino=d, status=st, origens=sorted(origens))
        elif isinstance(st, str) and st and st != "robots":
            add("FAIL", "quebrado", f"{st} {d} (sem resposta; linkada em {n} página(s))",
                destino=d, status=st, origens=sorted(origens))
    return achados


# ------------------------------------------------------------------ saída
TITULOS = {
    "quebrado": "Links internos quebrados (4xx/5xx/sem resposta)",
    "redireciona": "Links internos que redirecionam (3xx)",
    "nofollow": "rel=nofollow em link interno",
    "rastreio": "Links internos com parâmetro de rastreio",
    "orfa": "Páginas órfãs (sitemap sem link de entrada)",
    "poucos_inlinks": "Poucos links de entrada",
    "profundidade": "Profundidade de clique",
    "link_repetido": "Mesma URL linkada 2+ vezes no mesmo corpo",
    "ancora_generica": "Âncoras genéricas",
    "conflito_ancora": "Mesma âncora para URLs diferentes",
    "muitas_ancoras": "URLs com muitas âncoras diferentes",
}


def imprime(res: dict, achados: list[dict], limite: int) -> None:
    html = [p for u, p in res["paginas"].items() if p.get("html") and p.get("final", u) == u]
    print(f"=== {NOME}: {res['inicio']} ===")
    print(f"{len(html)} página(s) HTML rastreada(s) | {len(res['arestas'])} link(s) interno(s) | "
          f"{len({a['destino'] for a in res['arestas']})} destino(s) | {res['requisicoes']} requisição(ões)")
    if res["sitemap"]:
        print(f"sitemap: {len(res['sitemap'])} URL(s)")
    for e in res["erros"]:
        print(f"  aviso: {e}")
    if res["limite_atingido"]:
        print("  aviso: limite --max-urls atingido; links de entrada e órfãs podem estar subestimados")
    if res["robots"]:
        print(f"  aviso: {len(res['robots'])} URL(s) bloqueada(s) pelo robots.txt não foram rastreadas")
    if res["nao_checados"]:
        print(f"  aviso: {res['nao_checados']} destino(s) sem status conferido (limite ou --sem-status)")
    if res["eventos_429"]:
        print(f"  aviso: {len(res['eventos_429'])} resposta(s) 429 persistente(s); aumente --delay")
    grupos = defaultdict(list)
    for a in achados:
        grupos[a["regra"]].append(a)
    for regra, titulo in TITULOS.items():
        itens = grupos.get(regra, [])
        if not itens:
            continue
        print(f"\n{titulo}: {len(itens)}")
        for a in itens[:limite]:
            print(f"  {a['nivel']:<8} {a['mensagem']}")
        if len(itens) > limite:
            print(f"  ... e mais {len(itens) - limite} (ver --json/--csv)")
    aten = sum(a["nivel"] == "ATENÇÃO" for a in achados)
    fail = sum(a["nivel"] == "FAIL" for a in achados)
    info = sum(a["nivel"] == "INFO" for a in achados)
    print(f"\nResumo: FAIL {fail} | ATENÇÃO {aten} | INFO {info}")
    print("(Checagem mecânica. Limiares são padrões ajustáveis, não regra oficial de buscador.)")


def main() -> None:
    ap = argparse.ArgumentParser(description="Auditoria de links internos por crawl educado de um único host.")
    ap.add_argument("url", nargs="?", help="URL inicial do crawl")
    ap.add_argument("--sitemap", help="URL do sitemap (ou índice de sitemaps); habilita a checagem de órfãs")
    ap.add_argument("--max-urls", type=int, default=300, help="máximo de páginas rastreadas (padrão 300)")
    ap.add_argument("--delay", type=float, default=1.0, help="intervalo entre requisições em segundos (padrão 1.0)")
    ap.add_argument("--timeout", type=float, default=15.0, help="tempo limite por requisição em segundos (padrão 15)")
    ap.add_argument("--body-only", action="store_true", help="grafo só com links do conteúdo principal")
    ap.add_argument("--min-inlinks", type=int, default=2, help="mínimo de páginas que linkam para cada página (padrão 2)")
    ap.add_argument("--max-depth", type=int, default=3, help="profundidade de clique máxima a partir da inicial (padrão 3)")
    ap.add_argument("--max-ancoras", type=int, default=5, help="a partir de quantas âncoras diferentes uma URL é listada (padrão 5)")
    ap.add_argument("--barra-final", choices=("keep", "add", "remove"), default="keep",
                    help="normalização da barra final: keep (padrão), add ou remove")
    ap.add_argument("--sem-status", action="store_true", help="não confere o status dos destinos não rastreados")
    ap.add_argument("--limite-lista", type=int, default=15, help="itens por seção no terminal (padrão 15)")
    ap.add_argument("--csv", metavar="ARQUIVO", help="grava as arestas (origem, destino, âncora, nofollow, status) em CSV")
    ap.add_argument("--json", metavar="ARQUIVO", help="grava o relatório completo em JSON")
    ap.add_argument("--strict", action="store_true", help="código de saída 1 se houver ATENÇÃO ou FAIL")
    args = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if not args.url and not args.sitemap:
        ap.error("informe a URL inicial ou --sitemap")
    for u in (args.url, args.sitemap):
        if u and not u.lower().startswith(("http://", "https://")):
            ap.error(f"URL inválida: {u}")

    res = audita(args)
    achados = analisa(res, args)
    imprime(res, achados, args.limite_lista)

    if args.csv:
        with open(args.csv, "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["origem", "destino", "ancora", "nofollow", "status", "no_corpo"])
            for a in res["arestas"]:
                w.writerow([a["origem"], a["destino"], a["ancora"], int(a["nofollow"]), a["status"], int(a["no_corpo"])])
        print(f"CSV gravado em {args.csv}")
    if args.json:
        saida = {
            "ferramenta": NOME, "gerado_em": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "inicio": res["inicio"],
            "parametros": {k: v for k, v in vars(args).items() if k not in ("csv", "json")},
            "paginas": list(res["paginas"].values()), "sitemap": res["sitemap"],
            "achados": achados, "arestas": res["arestas"], "requisicoes": res["requisicoes"],
        }
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(saida, fh, ensure_ascii=False, indent=2)
        print(f"JSON gravado em {args.json}")
    if args.strict and any(a["nivel"] in ("ATENÇÃO", "FAIL") for a in achados):
        sys.exit(1)


if __name__ == "__main__":
    main()
