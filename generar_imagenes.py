#!/usr/bin/env python3
"""Crea la imagen de cada noticia para WhatsApp y redes (noticia/img/<id>.jpg, 1200 × 630)
y la vertical del dato del día para historias (noticia/img/historia-del-dia.jpg, 1080 × 1920).

Lo llama generar_paginas.py. Usa Google Chrome para dibujar; si no está, no hace nada y las páginas
usan compartir.png. Solo rehace las imágenes cuyo contenido cambió (noticia/img/indice.json).
"""
import concurrent.futures, datetime, hashlib, html, json, os, pathlib, re, shutil, subprocess, tempfile

RAIZ = pathlib.Path(__file__).resolve().parent
DIR = RAIZ / 'noticia' / 'img'
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
MES = 'ene feb mar abr may jun jul ago sep oct nov dic'.split()
DISENO = '2'  # cambiar para rehacer todas

def e(s):
    s = re.sub(r'(\d) %', '\\1\u00a0%', re.sub(r'(G\.|US\$) (?=\d)', '\\1\u00a0', str(s)))
    return html.escape(s)

def numero(v, u):
    s = f'{v:,}'.replace(',', '_').replace('.', ',').replace('_', '.')
    return s + ('\u00a0%' if u.startswith('%') else '')

CATALOGO = json.loads((RAIZ / 'fotos/catalogo.json').read_text(encoding='utf-8'))

def panel(n):
    """Historia vertical: el gráfico de barras de la noticia o, si no tiene, otras cifras clave."""
    f = n.get('fig') or {}; R = f.get('rows') or []; u = f.get('u', '')
    if f.get('k') == 'barras' and 2 <= len(R) <= 6 and all(isinstance(r[1], (int, float)) and r[1] >= 0 for r in R) and max(r[1] for r in R) > 0:
        tope = max(r[1] for r in R)
        tit = '' if u == '%' else re.sub(r'\bM\b', 'millones', u)
        filas = ''.join(f'<div class="r{" on" if len(r) > 2 and r[2] else ""}"><span>{e(r[0])}</span><i><u style="width:{r[1] / tope * 100:.1f}%"></u></i><b>{numero(r[1], u)}</b></div>' for r in R)
        return f'<div class="p bars">{f"<p>{e(tit[0].upper() + tit[1:])}</p>" if tit else ""}{filas}</div>'
    otros = [(v, d) for v, d in n.get('datos') or [] if v != n['clave'][0] and len(v) <= 20 and len(d) <= 75 and re.search(r'\d', v) and not re.search(r'\b20\d\d$', v)][:3]
    if not otros: return ''
    return '<div class="p mas">' + ''.join(f'<div><b>{e(v)}</b><span>{e(d)}</span></div>' for v, d in otros) + '</div>'

CSS = '''*{box-sizing:border-box;margin:0}html{background:#071C3A}body{background:linear-gradient(140deg,#0D3263,#071C3A);color:#fff;font-family:"Avenir Next",Avenir,"Segoe UI",sans-serif;overflow:hidden;position:relative}
.m{display:flex;align-items:center;font-weight:700}.m img{border-radius:22%}.m em{font-style:normal;color:#FFCA25}.m time{margin-left:auto;font-weight:500;color:#A9BBD6}
.k{color:#FFCA25;font-weight:800;letter-spacing:-.02em;line-height:1;white-space:nowrap;width:max-content}.c{font-weight:700;line-height:1.18;text-wrap:balance}
.p p{color:#A9BBD6}.r{display:grid;align-items:center}.r span{color:#D3DEEF;line-height:1.1}.r u{display:block;background:#3672BD;border-radius:5px;min-width:4px}.r.on u{background:#FFCA25}.r b{text-align:right;white-space:nowrap}
.mas div{border-left:5px solid #3672BD}.mas b{display:block;line-height:1.1}.mas span{color:#D3DEEF;line-height:1.25;display:block}
.ft{position:absolute;inset:0;background-size:cover;background-position:center}.ft:after{content:"";position:absolute;inset:0}.m,.g,.z,.cr{position:relative}.cr{position:absolute;color:#ffffffd0;text-shadow:0 1px 4px #000}.g>div{min-width:0}.t{line-height:1.22;font-weight:600;text-wrap:balance}.f{color:#A9BBD6}'''
ANCHA = '''.ft:after{background:linear-gradient(90deg,#071C3Af7 0,#071C3Ae8 38%,#071C3A66 64%,#071C3A00 92%),linear-gradient(0deg,#071C3Af2 0,#071C3Ab0 24%,#071C3A00 40%)}.g.uno>div{max-width:760px}.m time{text-shadow:0 1px 5px #000}.m time,.f{color:#fff}.cr{right:18px;top:14px;font-size:13px}body{width:1200px;height:630px;padding:42px 54px}.m{font-size:30px;gap:15px}.m img{width:60px}.m time{font-size:22px}
.g{display:grid;grid-template-columns:minmax(0,1fr) 500px;gap:52px;align-items:center;height:330px;margin-top:22px}.g.uno{grid-template-columns:minmax(0,1fr)}.k{font-size:158px}.c{font-size:37px;margin-top:12px;max-height:134px}
.p p{font-size:20px;margin-bottom:10px}.r{grid-template-columns:150px 1fr max-content;gap:12px;font-size:22px;margin:13px 0}.r span{font-size:20px}.r u{height:24px}.mas{display:grid;gap:20px}.mas div{padding-left:18px}.mas b{font-size:34px}.mas span{font-size:20px;margin-top:3px}
.z{position:absolute;left:54px;right:54px;bottom:34px;border-top:2px solid #ffffff2e;padding-top:18px;display:grid;grid-template-columns:minmax(0,1fr) max-content;gap:40px;align-items:end}.t{font-size:27px;max-height:68px}.f{font-size:19px;text-align:right;line-height:1.35}'''
ALTA = '''html,body{background:#071C3A}.ft{inset:0 0 auto;height:1080px}.ft:after{background:linear-gradient(180deg,#071C3Acc 0,#071C3A66 26%,#071C3A8c 45%,#071C3A 100%)}.cr{left:84px;bottom:120px;font-size:24px}body{width:1080px;height:1920px;padding:250px 84px 0}.m{font-size:46px;gap:22px}.m img{width:96px}.m time{display:none}.g{margin-top:210px;display:grid;grid-template-columns:minmax(0,1fr)}.k{font-size:240px}.c{font-size:62px;margin-top:24px;max-height:300px}
.g>div{min-width:0}.p{margin-top:76px}.p p{font-size:34px;margin-bottom:16px}.r{grid-template-columns:270px 1fr max-content;gap:18px;font-size:38px;margin:24px 0}.r span{font-size:34px}.r u{height:40px}.mas{display:grid;gap:38px}.mas div{padding-left:28px}.mas b{font-size:60px}.mas span{font-size:35px;margin-top:6px}
.z{margin-top:72px;border-top:2px solid #ffffff2e;padding-top:40px}.t{font-size:43px}.f{font-size:32px;margin-top:22px}'''
# La cifra y los textos largos se achican hasta que entran.
AJUSTE = '''<script>const F=(q,ok)=>document.querySelectorAll(q).forEach(x=>{let s=parseFloat(getComputedStyle(x).fontSize),m=s*.42;while(!ok(x)&&s>m){s-=1;x.style.fontSize=s+'px'}});
F('.k',x=>x.offsetWidth<=x.parentNode.clientWidth);document.querySelectorAll('.k').forEach(x=>{if(x.offsetWidth>x.parentNode.clientWidth){x.style.whiteSpace='normal';x.style.width='auto';x.style.fontSize=(innerHeight<innerWidth?92:150)+'px'}});
F('.c,.t',x=>{const h=parseFloat(getComputedStyle(x).maxHeight);return !h||x.scrollHeight<=h+1});
const p=document.querySelector('.g>.p'),g=document.querySelector('.g');if(p&&innerHeight>innerWidth){let z=1;while(document.querySelector('.z').getBoundingClientRect().bottom>1730&&z>.55){z-=.03;p.style.zoom=z}}if(p&&innerHeight<innerWidth){let z=1;while(p.offsetHeight>g.clientHeight&&z>.6){z-=.03;p.style.zoom=z}}
const L=[...document.querySelectorAll('.k,.c,.t,.p,.z')].filter(x=>{const r=x.getBoundingClientRect();return r.right>innerWidth-20||r.bottom>innerHeight-10||r.left<20});document.title=L.length?'DESBORDA':'ok'</script>'''

def tarjeta(n, alta=False):
    a, m, d = map(int, n['fecha'].split('-')); c = CATALOGO.get(n.get('foto')); p = panel(n) if alta or not c else ''
    foto = f'<div class="ft" style="background-image:url({(RAIZ / "fotos" / (n["foto"] + ".jpg")).as_uri()})"></div>' if c else ''
    cred = f'<div class="cr">Foto ilustrativa: {html.escape(c["credito"])}</div>' if c else ''
    return f'''<!doctype html><html lang="es"><meta charset="utf-8"><title>-</title><style>{CSS}{ALTA if alta else ANCHA}</style><body>{foto}
<div class="m"><img src="{(RAIZ / 'iconos/icono-512.png').as_uri()}"><span>Economía en las <em>Noticias</em></span><time>{'Columna de opinión · ' if n.get('opinion') else ''}{d} {MES[m - 1]} {a}</time></div>
<div class="g{'' if p else ' uno'}"><div><div class="k">{e(n['clave'][0])}</div><div class="c">{e(n['clave'][1])}</div></div>{p}</div>
<div class="z"><div class="t">{e(n['titulo'])}</div><div class="f">Por el Profe Hugo Rivarola{' · ' if alta else '<br>'}Fuente: {e(n['medio'])}</div></div>{cred}{AJUSTE}</body></html>'''

def dato_del_dia(N):
    """La misma noticia que elige la portada en datoHTML() de index.html."""
    S = sorted(N, key=lambda n: n['fecha'], reverse=True); f = datetime.date.fromisoformat
    con = [n for n in S if n.get('clave') and not n.get('opinion') and (f(S[0]['fecha']) - f(n['fecha'])).days <= 2]
    otras = [n for n in con if n not in S[:3]]
    return next((n for n in otras if re.search(r'[%$₲]|G\. ', n['clave'][0])), (otras or con or [None])[0])

def dibujar(tmp, nombre, codigo, w, h):
    base = pathlib.Path(tmp); src, png = base / f'{nombre}.html', base / f'{nombre}.png'
    src.write_text(codigo, encoding='utf-8')
    subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check', '--hide-scrollbars', '--force-device-scale-factor=1',
                    f'--user-data-dir={base / ("perfil-" + nombre)}', f'--window-size={w},{h}', f'--screenshot={png}', src.as_uri()], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=45)
    subprocess.run(['/usr/bin/sips', '-s', 'format', 'jpeg', '-s', 'formatOptions', '80', str(png), '--out', str(DIR / f'{nombre}.jpg')], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return nombre

def crear(noticias, del_dia):
    if not os.path.exists(CHROME): print('Sin Google Chrome: no se crean imágenes nuevas'); return
    DIR.mkdir(parents=True, exist_ok=True); ind = DIR / 'indice.json'
    hechas = json.loads(ind.read_text()) if ind.exists() else {}
    trabajos = [(n['id'], tarjeta(n), 1200, 630) for n in noticias if n.get('clave')]
    dia = dato_del_dia(del_dia)
    if dia: trabajos.append(('historia-del-dia', tarjeta(dia, True), 1080, 1920))
    firma = {t[0]: hashlib.sha1((DISENO + t[1].replace(RAIZ.as_uri(), '')).encode()).hexdigest()[:12] for t in trabajos}
    faltan = [t for t in trabajos if hechas.get(t[0]) != firma[t[0]] or not (DIR / f'{t[0]}.jpg').exists()]
    malas = []
    tmp = tempfile.mkdtemp(prefix='enp-')
    try:
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            for t, r in [(t, ex.submit(dibujar, tmp, *t)) for t in faltan]:
                try: hechas[r.result()] = firma[t[0]]
                except Exception: malas.append(t[0])
    finally: shutil.rmtree(tmp, ignore_errors=True)
    ind.write_text(json.dumps(dict(sorted(hechas.items())), indent=0) + '\n')
    print(f'{len(faltan) - len(malas)} imágenes nuevas' + (f'; AVISO: no se pudieron crear {", ".join(malas)}' if malas else ''))
