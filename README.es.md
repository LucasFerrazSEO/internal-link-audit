[English](README.md) · [Português (Brasil)](README.pt-BR.md) · **Español**

# internal-link-audit

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)

`internal-link-audit` es una herramienta de línea de comandos gratuita y de
código abierto que rastrea un solo host de forma respetuosa, construye el
grafo de enlaces internos e informa problemas técnicos y editoriales:
páginas huérfanas, páginas con pocos enlaces de entrada, páginas profundas,
la misma URL enlazada dos veces en un texto, anclas genéricas, conflictos de
anclas, `nofollow` interno, enlaces internos que redirigen o están rotos y
parámetros de seguimiento en enlaces internos.

Creado y mantenido por [Lucas Ferraz](https://lucasferraz.com), especialista en SEO y Generative Engine Optimization en Brasil, bajo la licencia MIT. Para citarlo, usa **Cite this repository** en GitHub (`CITATION.cff`).

La herramienta imprime el informe en portugués de Brasil.

## De un vistazo

| | |
|---|---|
| Qué es | Herramienta de línea de comandos que rastrea el sitio y audita los enlaces internos |
| Para quién es | Profesionales de SEO y editores que auditan los enlaces internos de un sitio |
| Problema que resuelve | Los rastreadores que se quedan en el código de estado no ven problemas editoriales como enlaces repetidos en un texto, anclas genéricas y páginas que solo conoce el sitemap |
| Qué verifica | Páginas huérfanas, enlaces de entrada y profundidad de clic, misma URL enlazada dos veces en un cuerpo, anclas genéricas y conflictos de ancla, nofollow interno, enlaces con redirección y rotos, parámetros de seguimiento |
| Entrada | URL inicial y, de forma opcional, la URL del sitemap |
| Salida | Informe en la terminal, CSV con una fila por enlace interno, JSON, código de salida 1 con --strict |
| Requisitos | Python 3.9+, requests, beautifulsoup4 y lxml |
| Dónde se ejecuta | Rastrea un host por la red, lee el robots.txt y espera 1 segundo entre solicitudes por defecto |
| Idioma del informe | Portugués de Brasil |
| Limitaciones | No ejecuta JavaScript, y con un --max-urls bajo los enlaces de entrada quedan subestimados y las huérfanas sobrestimadas |
| Licencia | MIT |
| Autor | [Lucas Ferraz](https://lucasferraz.com) ([ORCID](https://orcid.org/0009-0004-1265-7226)), fundador de [Lucas Ferraz SEO](https://lucasferrazseo.com), agencia de SEO y GEO con sede en Belo Horizonte, Brasil, que atiende a empresas de todo Brasil y a brasileños con empresa en cualquier país |
| Cómo citar | `Cite this repository` (`CITATION.cff`) |

## Contenido

- [De un vistazo](#de-un-vistazo)
- [Antecedentes](#antecedentes)
- [Qué verifica](#qué-verifica)
- [Requisitos](#requisitos)
- [Instalación](#instalación)
- [Uso](#uso)
- [Preguntas frecuentes](#preguntas-frecuentes)
- [Limitaciones](#limitaciones)
- [Metodología](#metodología)
- [Más información](#más-información)
- [Repositorios relacionados](#repositorios-relacionados)
- [Cómo contribuir](#cómo-contribuir)
- [Autor](#autor)
- [Licencia](#licencia)

## Antecedentes

La mayoría de los rastreadores de enlaces se quedan en los códigos de
estado. El enlazado interno también tiene reglas editoriales que ningún
código de estado revela: un texto que enlaza la misma página tres veces, un
"leer más" que no le dice a nadie qué hay del otro lado, la misma ancla que
lleva a los lectores a dos páginas distintas, una página que solo conoce el
sitemap. `internal-link-audit` verifica esas reglas junto con las técnicas y
puede separar los enlaces escritos en el cuerpo del texto de los enlaces
repetidos en el menú y el pie de todas las páginas.

## Qué verifica

1. **Páginas huérfanas.** URL listadas en el sitemap a las que ninguna
   página rastreada enlaza (requiere `--sitemap`).
2. **Pocos enlaces de entrada.** Páginas enlazadas desde menos de
   `--min-inlinks` páginas distintas (2 por defecto).
3. **Profundidad de clic.** Páginas a más de `--max-depth` clics de la URL
   inicial (3 por defecto) y páginas a las que solo se llega por el sitemap.
4. **La misma URL enlazada dos veces en un cuerpo.** La regla editorial "una
   URL, un enlace por texto", siempre medida en el contenido principal.
5. **Anclas genéricas.** "clique aqui", "saiba mais", "leia mais", "aqui",
   "veja mais", "click here", "read more", "learn more" y similares.
6. **Conflicto de anclas.** La misma ancla exacta (sin distinguir mayúsculas
   ni puntuación) apuntando a URL distintas en el cuerpo del texto.
7. **Muchas anclas distintas para una URL.** Se listan para revisión a
   partir de `--max-ancoras` anclas distintas (5 por defecto). Es
   información, no una advertencia.
8. **`rel=nofollow` interno.**
9. **Enlaces internos que redirigen (3xx) o están rotos (4xx, 5xx, sin
   respuesta).** El estado de los destinos no rastreados se verifica con una
   solicitud HEAD respetuosa, sin seguir redirecciones.
10. **Parámetros de seguimiento en enlaces internos** (`utm_*`, `fbclid`,
    `gclid` y otros).

Por defecto, el grafo usa todos los enlaces de la página. Con `--body-only`
usa solo el contenido principal (`main`, `article`, `role=main` o clases de
contenido comunes), sin `nav`, `header`, `footer` ni `aside`. Las URL se
normalizan: se quita el fragmento, el host pasa a minúsculas y la barra
final se mantiene, se agrega o se quita con `--barra-final`.

## Requisitos

Python 3.9 o superior, `requests`, `beautifulsoup4` y `lxml` (vea
`requirements.txt`).

## Instalación

```bash
git clone https://github.com/LucasFerrazSEO/internal-link-audit.git
cd internal-link-audit
pip install -r requirements.txt
```

## Uso

**1. Rastree desde una URL inicial y el sitemap.**

```bash
python internal_link_audit.py https://lucasferraz.com/ --sitemap https://lucasferraz.com/sitemap.xml --max-urls 40 --csv arestas.csv
```

Una salida real, ejecutada el 2026-09-28 y acortada con "...":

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

Lea la primera línea de aviso antes de actuar sobre las huérfanas. Con
`--max-urls 40` el rastreo se detuvo antes de leer todo el sitio, así que
las 4 "huérfanas" eran páginas enlazadas solo desde páginas a las que el
rastreo nunca llegó. Un rastreo completo del mismo sitio (`--max-urls 120`,
62 páginas HTML) encontró 0 huérfanas y en su lugar informó esas páginas con
profundidad 4.

**2. Solo los enlaces escritos en el texto.**

```bash
python internal_link_audit.py https://example.com/ --body-only
```

**3. Ajuste los umbrales** a la estructura de su sitio. Son valores
editoriales por defecto, no una regla de buscador.

```bash
python internal_link_audit.py https://example.com/ --min-inlinks 3 --max-depth 4 --max-ancoras 8
```

**4. Exporte y automatice.**

```bash
python internal_link_audit.py https://example.com/ --csv arestas.csv --json relatorio.json
python internal_link_audit.py https://example.com/ --strict   # exit code 1 on ATENÇÃO or FAIL
```

El CSV tiene una fila por enlace interno: `origem`, `destino`, `ancora`,
`nofollow`, `status` y `no_corpo` (1 cuando el enlace está en el contenido
principal).

**5. Rastree de forma respetuosa.** La herramienta lee `robots.txt` y omite
las URL bloqueadas, se identifica con el User-Agent
`internal-link-audit/1.0 (+https://github.com/LucasFerrazSEO/internal-link-audit)`,
espera `--delay` segundos entre solicitudes (1.0 por defecto), reintenta una
vez un 429 después de esperar y se detiene en `--max-urls` páginas (300 por
defecto).

```bash
python internal_link_audit.py https://example.com/ --delay 2 --max-urls 100
```

## Preguntas frecuentes

**¿internal-link-audit es gratuito?**
Sí. Es de código abierto bajo la licencia MIT, sin registro y sin límite de
uso.

**¿Por qué se señala enlazar la misma URL dos veces en un texto?**
Es una regla editorial: una URL, un enlace por texto. Un segundo enlace a la
misma página no agrega un camino nuevo para el lector y compite con el
primero por el ancla. Si su política editorial lo permite, ignore esa
sección.

**¿2 enlaces de entrada y profundidad 3 son límites oficiales?**
No. Son valores por defecto ajustables. Ningún buscador publica un número
mínimo oficial de enlaces internos ni una profundidad de clic máxima. Defina
los valores que correspondan a la arquitectura de su sitio.

**¿Por qué una página apareció como huérfana si tiene enlaces?**
Normalmente porque el rastreo alcanzó `--max-urls` antes de llegar a las
páginas que la enlazan. El informe avisa cuando se alcanza el límite. Suba
el límite y ejecute de nuevo antes de corregir nada.

**¿Funciona en sitios con JavaScript?**
Solo para los enlaces presentes en el HTML que devuelve el servidor. Los
enlaces creados en el navegador no se ven.

## Limitaciones

La herramienta no ejecuta JavaScript. La detección del contenido principal
es heurística y puede incluir u omitir bloques en plantillas poco comunes.
Con un `--max-urls` bajo, los enlaces de entrada quedan subestimados y las
huérfanas, sobrestimadas. Las verificaciones de estado usan HEAD, y algunos
servidores responden a HEAD de forma distinta que a GET. La herramienta
rastrea un solo host (la variante `www` se trata como el mismo host) e
ignora los enlaces bajo `/cdn-cgi/`. Nada en el informe es una promesa de
posiciones ni de citas en IA.

## Metodología

Las verificaciones vienen de reglas editoriales internas de
[lucasferrazseo.com](https://lucasferrazseo.com): una URL, un enlace por
texto; no se permite `nofollow` interno; un enlace roto entra en el lote de
conformidad. Aquí están generalizadas para uso público, sin reglas
específicas del sitio ni de ningún CMS.

## Más información

Estas páginas explican el tema con más detalle. Están escritas en portugués de Brasil.

- [O que é link interno?](https://lucasferrazseo.com/glossario/link-interno/) (entrada del glosario de Lucas Ferraz SEO): para qué sirve el enlace interno, los 4 tipos, cómo armar pilar y clúster y encontrar páginas huérfanas.
- [Profundidade de clique em SEO e como medir no crawler](https://lucasferraz.com/blog/profundidade-de-clique/) (artículo en lucasferraz.com): lo que Google ha dicho sobre los clics desde la página de inicio y un script que mide la distancia de cada URL.
- [O que é topic cluster?](https://lucasferrazseo.com/glossario/topic-cluster/) (entrada del glosario de Lucas Ferraz SEO): cómo se organiza el grupo de páginas enlazadas en torno a un tema, con un ejemplo real.

## Repositorios relacionados

Otros repositorios de código abierto del mismo autor:

- [sitemap-lastmod-audit](https://github.com/LucasFerrazSEO/sitemap-lastmod-audit): Auditoría de la precisión del lastmod del sitemap: fechas de compilación, valores inválidos o futuros, diferencias con la página.
- [sitemap-similarity-check](https://github.com/LucasFerrazSEO/sitemap-similarity-check): Encuentra páginas casi duplicadas y títulos parecidos en un sitemap.
- [heading-structure-lint](https://github.com/LucasFerrazSEO/heading-structure-lint): CLI que revisa la jerarquía de encabezados: H1 único, sin niveles saltados, sin encabezados vacíos.
- [gsc-cannibalization-finder](https://github.com/LucasFerrazSEO/gsc-cannibalization-finder): Encuentra consultas de Google Search Console repartidas entre dos o más URL del sitio.
- [free-open-source-seo-tools](https://github.com/LucasFerrazSEO/free-open-source-seo-tools): Lista verificada de herramientas de SEO gratuitas y de código abierto por tarea, con licencia y límites.

## Cómo contribuir

Los informes de errores y las sugerencias son bienvenidos en [GitHub Issues](https://github.com/LucasFerrazSEO/internal-link-audit/issues).

## Autor

[Lucas Ferraz](https://lucasferraz.com) es especialista en SEO, desarrollo de sitios web y Generative Engine Optimization y fundador de [Lucas Ferraz SEO](https://lucasferrazseo.com). ORCID: [0009-0004-1265-7226](https://orcid.org/0009-0004-1265-7226).

## Licencia

MIT. Vea [LICENSE](LICENSE).
