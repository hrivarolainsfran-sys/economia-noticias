#!/usr/bin/env python3
"""Le pone a cada noticia una foto de la carpeta fotos/ (campo «foto» en datos.json y archivo.json).

Lo llama generar_paginas.py. Una noticia que ya tiene «foto» no se toca: para cambiarla, escribir otra clave
de fotos/catalogo.json. Si ninguna regla coincide, usa una foto general de Asunción o de economía.
Las fotos son ilustrativas: no muestran el hecho de la noticia, y la página lo aclara.
"""
import json, pathlib, re, unicodedata

RAIZ = pathlib.Path(__file__).resolve().parent
# (palabras del título o del id, temas de foto). Gana la primera regla que coincide.
REGLAS = [
    (r'^(tpm|bcp|costo-politica)|\btpm-|bcp-(proyec|tpm|caballero)|costo-politica', 'bcp economia oficinas'), (r'dnit-ueno|recaudacion|gasto-social', 'impuestos'),
    (r'inflacion', 'super mercado'), (r'confianza-consumidor|confianza-octubre|consumo-cae|miseria', 'billetera ropa super'), (r'china-taiwan|nuevos-destinos', 'contenedores'),
    (r'mipymes-fogapy|mipymes-ventas', 'ropa'), (r'crecimiento-2027', 'asuncion economia'),
    (r'cemento|subsidio-transporte-obras|vialeras|mopc|infraestruct|desague', 'obra ruta'),
    (r'corredor bioceanico', 'camino'), (r'linea-emboscada|apagon|electroint|ceal|ande-|\bande\b', 'torres'),
    (r'centro de datos|centros de datos|kuntur|inteligencia artif', 'datos'),
    (r'ganad|faena|ternero|frigorific|cpc-', 'ganado carne'), (r'pollo|avicola', 'pollo'), (r'cerdo|porcin', 'cerdo'),
    (r'carne|sanidad animal', 'carne ganado'), (r'pepino', 'pepino'), (r'tomate(?!.*cebolla)', 'tomate'), (r'cebolla|frutihort', 'mercado'),
    (r'trigo', 'trigo'), (r'maiz', 'maiz'), (r'chia', 'chia'), (r'soja-inundacion|dragado|puerto(?!.*dolar)|hidrovia|fluvial|bajante', 'barcaza'),
    (r'soja(?!.*dolar)(?!.*superavit)', 'soja'), (r'maquinaria', 'tractor'), (r'el-nino|agro-oferta|campo espanol|dolar-agro|capeco', 'tractor soja'),
    (r'pesc', 'pesca'), (r'forestal|madera', 'madera'), (r'deforest', 'bosque'), (r'bombero', 'bomberos'), (r'tabaco', 'tabaco'),
    (r'hambre', 'almuerzo'), (r'pisa|estudiantes', 'aula'), (r'farmac', 'farmacia'), (r'spotify|apuestas|conatel', 'celular'),
    (r'autos? electric', 'electrico'), (r'petroleo', 'petroleo'), (r'gas-petropar', 'gas'), (r'petropar|diesel|gasoil|combustible', 'nafta'),
    (r'pasaje', 'bus'), (r'itaipu|yacyreta|represa', 'itaipu'), (r'energia|electric|uranio|hidrogeno|atome', 'torres'),
    (r'inundacion-hogares|suspension-laboral', 'inundacion'), (r'temporal-comercio', 'tormenta'),
    (r'jubil|pension|adultos mayores|caja fiscal', 'mayores'), (r'vivienda|casas|roga', 'casa'), (r'edificios', 'asuncion obra'),
    (r'cajero|efectivo', 'cajero'), (r'tarjeta|bancard|usuraria', 'tarjeta'),
    (r'mercosur-ue|union europea|cupos-ue', 'europa'), (r'bolsa|cavapy|cadiem|fondos mutuos|acciones|bonos|bonistas|letras|riesgo pais|calificador|fitch|s&p|grado de inversion', 'bolsa'),
    (r'conacom|demanda|ley|denuncia|indemniz|ueno-vinculadas', 'ley contrato'),
    (r'ueno|bancos|asoban|encaje|garantia|cooperativ|morosidad|creditos', 'boveda ahorro contrato oficinas billetera cajero'),
    (r'dolar|guarani|reservas|remesa', 'dolar'), (r'maquila|industria|uip|productividad|ipp-|emple|ocupad|mtess|informalidad', 'fabrica deposito'),
    (r'export|import|arancel|comercio|mercosur|china|destinos|certificado', 'contenedores'),
    (r'black friday|ropa|multitiendas|ventas|mipymes|havan', 'ropa'), (r'inflacion|consum|precio|miseria', 'super mercado'),
    (r'salario|desempleo', 'fabrica deposito'), (r'pobreza|gini|desigual', 'billetera'),
    (r'impuest|recaud|tribut|dnit|10-10-10|presupuesto|pgn|deficit|deuda|prestamos|financiamiento|mef|gasto social|fmi', 'impuestos economia'),
    (r'tasa|bcp|politica monetaria|liquidez', 'bcp ahorro economia oficinas'),
    (r'pib|imaep|crec|economia|invers|expectativas|confianza|proyec|gobierno|proteccion', 'asuncion economia oficinas'),
]
norma = lambda s: ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(c) != 'Mn')

def temas(n):
    t = norma(n['titulo']) + ' ' + n['id']
    return next((v.split() for r, v in REGLAS if re.search(r, t)), ['asuncion', 'economia'])

def asignar(noticias, cat):
    """Pone la foto menos usada del tema, y evita repetir la de las noticias vecinas. Devuelve cuántas asignó."""
    uso = {}; orden = sorted(noticias, key=lambda n: (n['fecha'], n['id'])); nuevas = 0
    for n in orden:
        if n.get('foto') in cat: uso[n['foto']] = uso.get(n['foto'], 0) + 1
    for i, n in enumerate(orden):
        if n.get('foto') in cat: continue
        op = [k for t in temas(n) for k in cat if re.fullmatch(t + r'-\d+', k)] or [k for k in cat if k.startswith('asuncion-')]
        cerca = {m.get('foto') for m in orden[max(0, i - 8):i + 9]}
        n['foto'] = min(op, key=lambda k: (k in cerca, uso.get(k, 0), op.index(k)))
        uso[n['foto']] = uso.get(n['foto'], 0) + 1; nuevas += 1
    return nuevas
