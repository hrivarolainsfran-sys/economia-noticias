#!/usr/bin/env python3
"""Crea una página propia por noticia (noticia/<id>.html), el índice noticia/index.html y sitemap.xml.

Antes elige una foto para las noticias que no tienen (elegir_foto.py) y crea las imágenes para compartir (generar_imagenes.py).
Uso: python3 generar_paginas.py   (después de cada cambio en datos.json o archivo.json)
Sirve para que Google encuentre cada noticia y para que al compartirla salga su título.
No borra páginas viejas: un enlace ya compartido tiene que seguir funcionando.
"""
import datetime, html, json, pathlib, re, sys, urllib.parse
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import elegir_foto, generar_imagenes

RAIZ = pathlib.Path(__file__).resolve().parent
BASE = 'https://hrivarolainsfran-sys.github.io/economia-noticias/'
SITIO = 'Economía en las Noticias'
UNI = {'micro': 'Microeconomía', 'macro': 'Macroeconomía', 'global': 'Economía global'}
MESES = 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split()
e = lambda s: html.escape(re.sub(r'(\d) %', '\\1\u00a0%', re.sub(r'(G\.|US\$) (?=\d)', '\\1\u00a0', str(s))), quote=True)

def fecha(s):
    a, m, d = map(int, s.split('-'))
    return f'{d} de {MESES[m - 1]} de {a}'

def corto(s, n=155):
    s = ' '.join(s.split())
    return s if len(s) <= n else s[:n].rsplit(' ', 1)[0].rstrip(' ,;:.(') + '…'

def web(u):
    return u if re.match(r'https?://', str(u)) else BASE

# El mismo código de GoatCounter que usa index.html (vacío = sin contador).
_c = re.search(r"const CONTADOR = '([a-z0-9-]*)'", (RAIZ / 'index.html').read_text(encoding='utf-8'))
CONTADOR = f'<script data-goatcounter="https://{_c[1]}.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script>\n' if _c and _c[1] else ''

def marco(titulo, desc, canon, cuerpo, tipo='article', extra='', imagen='compartir.png'):
    return f'''<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titulo)} · {SITIO}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{canon}">
<meta property="og:type" content="{tipo}">
<meta property="og:locale" content="es_PY">
<meta property="og:site_name" content="{SITIO}">
<meta property="og:title" content="{e(titulo)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{BASE}{imagen}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#09264C">
<link rel="icon" type="image/png" href="../iconos/icono-192.png">
<link rel="apple-touch-icon" href="../iconos/icono-180.png">
<link rel="stylesheet" href="estilo.css">
{extra}</head>
<body>
<header class="cab"><div class="in"><a class="marca" href="../"><img src="../iconos/icono-192.png" alt="" width="40" height="40"><b>Economía en las <i>Noticias</i></b></a><a class="bot" href="../">Ver lo de hoy</a></div></header>
<main class="in">
{cuerpo}
</main>
<footer><div class="in"><p>© 2026 Prof. Econ. Hugo Rivarola · {SITIO}</p><p>Los resúmenes y análisis son propios. Las cifras se toman de los artículos citados.</p><p><a href="../#quien-soy">Quién soy</a> · <a href="./">Todas las noticias</a> · <a href="../#boletin">Boletín por correo</a> · <a href="../#privacidad">Privacidad</a></p></div></footer>
{CONTADOR}</body>
</html>
'''

def barras(f, cap):
    filas = [r for r in f.get('rows', []) if len(r) > 1 and isinstance(r[1], (int, float))]
    if not filas: return ''
    tope = max(abs(r[1]) for r in filas) or 1
    num = lambda v: f'{v:,}'.replace(',', ' ').replace('.', ',').replace(' ', '.')
    li = ''.join(f'<li{" class=on" if len(r) > 2 and r[2] else ""}><span>{e(r[0])}</span><i style="width:{max(abs(r[1]) / tope * 100, 1):.0f}%"></i><b>{num(r[1])}</b></li>' for r in filas)
    return f'<figure><ul class="bar">{li}</ul><figcaption><b>{e(f.get("u", ""))}.</b> {e(cap)}</figcaption></figure>'

def pagina(n, por_id):
    canon = f'{BASE}noticia/{n["id"]}.html'
    desc = corto(n['resumen'])
    imagen = f'noticia/img/{n["id"]}.jpg' if (RAIZ / f'noticia/img/{n["id"]}.jpg').exists() else 'compartir.png'
    fuentes = [[n['medio'], n['url'], n['fecha']], *(n.get('mas') or [])]
    ev = n.get('evaluacion') or {}
    sec = lambda t, c: f'<section><h2>{t}</h2>{c}</section>\n' if c else ''
    grupo = lambda t, L: f'<div><h3>{t}</h3><ul>' + ''.join(f'<li><b>{e(a)}.</b> {e(b)}</li>' for a, b in L) + '</ul></div>' if L else ''
    datos = '<dl class="datos">' + ''.join(f'<div><dt>{e(v)}</dt><dd>{e(d)}</dd></div>' for v, d in n['datos']) + '</dl>' if n.get('datos') else ''
    if (n.get('fig') or {}).get('k') == 'barras': datos += barras(n['fig'], n.get('cap', ''))
    pasos = '<ol>' + ''.join(f'<li>{e(p)}</li>' for p in n['pasos']) + '</ol>' if n.get('pasos') else ''
    quien = grupo('Ganan', ev.get('ganan')) + grupo('Pierden', ev.get('pierden'))
    quien = f'<div class="dos">{quien}</div>' if quien else ''
    plazos = ''.join(f'<p><b>{t}:</b> {e(ev[k])}</p>' for t, k in (('En los próximos meses', 'corto'), ('Más adelante', 'largo'), ('En resumen', 'conclusion')) if ev.get(k))
    conc = '<dl class="conc">' + ''.join(f'<div><dt>{e(a)}</dt><dd>{e(b)}</dd></div>' for a, b in n['conceptos']) + '</dl>' if n.get('conceptos') else ''
    rel = [por_id[i] for i in n.get('rel') or [] if i in por_id and i != n['id']]
    rel = '<ul class="rel">' + ''.join(f'<li><a href="{r["id"]}.html">{e(r["titulo"])}</a></li>' for r in rel) + '</ul>' if rel else ''
    wa = 'https://wa.me/?text=' + urllib.parse.quote(f'{n["titulo"]}\n\nExplicado en simple, con su fuente: {canon}', safe='')
    ld = json.dumps({'@context': 'https://schema.org', '@type': 'NewsArticle', 'headline': n['titulo'][:110], 'description': desc,
                     'datePublished': n['fecha'], 'inLanguage': 'es-PY', 'mainEntityOfPage': canon, 'image': [BASE + imagen],
                     'author': {'@type': 'Person', 'name': 'Hugo Rivarola', 'url': BASE + '#quien-soy'},
                     'publisher': {'@type': 'Organization', 'name': SITIO, 'logo': {'@type': 'ImageObject', 'url': BASE + 'iconos/icono-512.png'}},
                     'isBasedOn': web(n['url'])}, ensure_ascii=False).replace('<', '\\u003c')
    guardar = f' <a class="bot cla" href="img/{n["id"]}.jpg" download="{n["id"]}.jpg">Guardar imagen</a>' if imagen != 'compartir.png' else ''
    clave = f'<p class="clave"><b>{e(n["clave"][0])}</b> <span>{e(n["clave"][1])}</span></p>' if n.get('clave') else ''
    c = generar_imagenes.CATALOGO.get(n.get('foto'))
    foto = f'<figure class="foto"><img src="../fotos/{n["foto"]}.jpg" alt="{e(c["alt"])}" width="1080" height="608"><figcaption>{e(c["alt"])}. Foto ilustrativa: {e(c["credito"])}</figcaption></figure>' if c else ''
    cuerpo = f'''<article>
<p class="mig"><a href="./">Todas las noticias</a> · {UNI.get(n["unidad"], "Economía")}{" · Columna de opinión" if n.get("opinion") else ""}</p>
<h1>{e(n["titulo"])}</h1>
<p class="aut"><time datetime="{n["fecha"]}">{fecha(n["fecha"])}</time> · Explicado por el Profe Hugo Rivarola</p>
<p class="dek">{e(n["resumen"])}</p>
{foto}
{clave}
<p class="acc"><a class="bot" href="../#n-{n["id"]}">Ver con el diagrama y la pregunta</a> <a class="bot wa" href="{e(wa)}" target="_blank" rel="noopener">Compartir por WhatsApp</a>{guardar}</p>
{sec("Por qué importa", f'<p>{e(n["contexto"])}</p>' + ("<p class='nota'>Las cifras de esta nota son cálculos del autor de la columna, no datos oficiales.</p>" if n.get("opinion") else ""))}{sec("Las cifras clave", datos)}{sec("Cómo se explica con economía", pasos)}{sec("¿A quién le afecta?", quien + plazos)}{sec("Palabras para entenderla", conc)}{sec("Fuente", '<ul class="rel">' + "".join(f'<li><a href="{e(web(u))}" target="_blank" rel="noopener">{e(m)}, {fecha(f)} ↗</a></li>' for m, u, f in fuentes) + "</ul>")}{sec("Noticias relacionadas", rel)}</article>
<aside class="sus"><div><h2>Lo más importante de la semana, en tu correo</h2><p>Gratis. Te das de baja cuando quieras.</p></div><a class="bot" href="../#boletin">Suscribirme gratis</a></aside>'''
    return marco(n['titulo'], desc, canon, cuerpo, imagen=imagen, extra=f'<meta property="article:published_time" content="{n["fecha"]}">\n<script type="application/ld+json">{ld}</script>\n')

def escribir(p, t):
    if p.exists() and p.read_text(encoding='utf-8') == t: return 0
    p.write_text(t, encoding='utf-8'); return 1

def main():
    d = json.loads((RAIZ / 'datos.json').read_text(encoding='utf-8'))
    a = json.loads((RAIZ / 'archivo.json').read_text(encoding='utf-8'))
    por_id = {}
    for n in d['noticias'] + (a if isinstance(a, list) else a.get('noticias', [])):
        if not re.fullmatch(r'[a-z0-9-]+', n['id']): sys.exit(f'Id no válido para una página: {n["id"]!r} (solo minúsculas, números y guiones)')
        datetime.date.fromisoformat(n['fecha']); por_id.setdefault(n['id'], n)
    cat = generar_imagenes.CATALOGO
    if elegir_foto.asignar(list(por_id.values()), cat):
        arch = a if isinstance(a, list) else a.get('noticias', [])
        for n in d['noticias'] + arch: n['foto'] = por_id[n['id']]['foto']
        for nombre, datos in (('datos.json', d), ('archivo.json', a)):
            (RAIZ / nombre).write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding='utf-8')
    escribir(RAIZ / 'fotos/catalogo.js', '/* Lo crea generar_paginas.py a partir de catalogo.json. */\nconst FOTO_CAT = ' + json.dumps({k: [v['alt'], v['credito']] for k, v in cat.items()}, ensure_ascii=False, separators=(',', ':')) + ';\n')
    todas = sorted(por_id.values(), key=lambda n: (n['fecha'], n['id']), reverse=True)
    dir_ = RAIZ / 'noticia'; dir_.mkdir(exist_ok=True)
    generar_imagenes.crear(todas, d['noticias'])
    cambios = sum(escribir(dir_ / f'{n["id"]}.html', pagina(n, por_id)) for n in todas)
    meses = {}
    for n in todas: meses.setdefault(n['fecha'][:7], []).append(n)
    lista = ''.join(f'<section><h2>{MESES[int(m[5:]) - 1].capitalize()} de {m[:4]}</h2><ul class="lis">' + ''.join(f'<li><time datetime="{n["fecha"]}">{int(n["fecha"][8:])}/{int(n["fecha"][5:7])}</time><a href="{n["id"]}.html">{e(n["titulo"])}</a></li>' for n in L) + '</ul></section>\n' for m, L in meses.items())
    cambios += escribir(dir_ / 'index.html', marco('Todas las noticias', 'Todas las noticias económicas de Paraguay explicadas en simple por el Profe Hugo Rivarola, ordenadas por fecha y con su fuente.', BASE + 'noticia/', f'<h1>Todas las noticias</h1>\n<p class="dek">Noticias económicas de Paraguay explicadas en simple, con su fuente.</p>\n{lista}', 'website'))
    url = lambda u, f: f'  <url><loc>{u}</loc><lastmod>{f}</lastmod></url>\n'
    cambios += escribir(RAIZ / 'sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + url(BASE, d['actualizado']) + url(BASE + 'noticia/', todas[0]['fecha']) + ''.join(url(f'{BASE}noticia/{n["id"]}.html', n['fecha']) for n in todas) + '</urlset>\n')
    ib = [p.name for p in dir_.glob('*.html') if re.search(r'\bIB\b', p.read_text(encoding='utf-8'))]
    if ib: print('AVISO: aparece «IB» en', ', '.join(ib))
    print(f'{len(todas)} noticias con página propia; {cambios} archivos nuevos o cambiados')

if __name__ == '__main__': main()
