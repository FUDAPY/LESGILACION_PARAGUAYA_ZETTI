#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generar_grafo.py — Construye el grafo de referencias normativas del acervo
(inspirado en el Knowledge Graph de RAGFlow) a partir de citas explícitas en
el cuerpo de los documentos.

Qué hace:
  - Reconoce en el texto solo citas literales con número y, cuando existe,
    año: Ley N° 1183/1985, Acordada Nº 1335/2019, Resolución ... Nº 388/2019,
    Decreto N° ..., Acuerdo y Sentencia Nº 79/2026, AyS Nº. 154 / 2026,
    Auto Interlocutorio Nº 1170/2025 y «Constitución Nacional».
  - Construye el catálogo de normas del acervo a partir de `numero_norma`
    del frontmatter (una norma puede estar contenida en varios documentos:
    p. ej. los 6 tomos del Código Civil).
  - Resuelve cada cita contra ese catálogo. Si no hay documento en el acervo,
    la cita se conserva como no resuelta (no se inventan destinos).
  - Guarda hasta 2 contextos literales por documento citante y norma, para
    poder verificar cada arista contra el texto original.

Salidas:
  docs/grafo-referencias.json → nodos (normas y documentos) y aristas (citas)
  docs/grafo-referencias.md   → resumen legible (más citadas, documentos etc.)

Uso:
  python3 scripts/generar_grafo.py
  python3 scripts/generar_grafo.py --check   # no escribe; exit 1 si hay cambios
"""
from __future__ import annotations

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generar_indice import (  # noqa: E402
    FUEROS_ORDEN, ROOT, SKIP_DIRS, md_link, parse_doc,
)

DOCS = os.path.join(ROOT, 'docs')
GRAFO_FILE = os.path.join(DOCS, 'grafo-referencias.json')
GRAFO_MD = os.path.join(DOCS, 'grafo-referencias.md')

# Número con separadores de miles opcionales (1.183 → 1183). La primera
# alternativa exige al menos un punto de miles para no cortar «1680» en «168».
NUM = r'(\d{1,3}(?:\.\d{3})+|\d+)(?![0-9])'
ANIO = r'(?:\s*/\s*(\d{2,4})(?![0-9]))?'

FAMILIAS = [
    ('acuerdo_sentencia', re.compile(
        r'\b(?:Acuerdo\s+y\s+Sentencia|AyS|A\.\s*y\s*S\.)\s*'
        r'(?:N(?:ro\.?|°|º|o)?\.?\s*)?' + NUM + ANIO, re.I)),
    ('auto_interlocutorio', re.compile(
        r'\bAuto\s+Interlocutorio\s+(?:N(?:ro\.?|°|º|o)?\.?\s*)?' + NUM + ANIO, re.I)),
    ('acordada', re.compile(
        r'\bAcordada\s+(?:(?:CSJ|de\s+la\s+CSJ)\s+)?'
        r'(?:N(?:ro\.?|°|º|o)?\.?\s*)?' + NUM + ANIO, re.I)),
    ('resolucion', re.compile(
        r'\bResoluci[óo]n\s+(?:[A-ZÁÉÍÓÚÑ]{2,12}\s+)?'
        r'(?:N(?:ro\.?|°|º|o)?\.?\s*)?' + NUM + ANIO, re.I)),
    ('decreto_ley', re.compile(
        r'\b(?:Decreto|Dto\.?)[-\s]+Ley\s+(?:N(?:ro\.?|°|º|o)?\.?\s*)?' + NUM + ANIO, re.I)),
    ('decreto', re.compile(
        r'\bDecreto\s+(?:N(?:ro\.?|°|º|o)?\.?\s*)?' + NUM + ANIO, re.I)),
    ('ley', re.compile(
        r'\bLey\s+(?:N(?:ro\.?|°|º|o)?\.?\s*)?' + NUM + ANIO, re.I)),
]

RE_CONSTITUCION = re.compile(r'\bConstituci[óo]n\s+Nacional\b', re.I)

FAMILIA_ETIQUETA = {
    'ley': 'Ley N°',
    'acordada': 'Acordada N°',
    'resolucion': 'Resolución N°',
    'decreto': 'Decreto N°',
    'decreto_ley': 'Decreto-Ley N°',
    'acuerdo_sentencia': 'Acuerdo y Sentencia N°',
    'auto_interlocutorio': 'Auto Interlocutorio N°',
    'constitucion': 'Constitución Nacional',
}


def normalizar_numero(raw: str) -> str:
    return raw.replace('.', '').lstrip('0') or '0'


def normalizar_anio_pivote(yy: int) -> str:
    """Año de dos dígitos → cuatro, con pivote 30 (30-99 → 19xx, 00-29 → 20xx)."""
    return str(1900 + yy if yy >= 30 else 2000 + yy)


def etiqueta_clave(clave: str) -> str:
    if clave.startswith('constitucion:'):
        anio = clave.split(':', 1)[1]
        return f'Constitución Nacional ({anio})'
    fam, num, anio = clave.split(':')
    base = f'{FAMILIA_ETIQUETA.get(fam, fam)} {num}'
    return f'{base}/{anio}' if anio and anio != '?' else base


def extraer_menciones(texto: str):
    """Devuelve menciones crudas: familia, numero, anio_raw, inicio, fin, texto."""
    salida = []
    for fam, rx in FAMILIAS:
        for m in rx.finditer(texto):
            raw = m.group(0).strip()
            # «ley» en minúscula solo se acepta con N°/Nº/No. o con año tras «/»
            # (evita falsos positivos como «la ley 1. Cada Estado»).
            if fam == 'ley' and raw[:1].islower():
                if not re.search(r'\bley\s+(?:N(?:ro\.?|°|º|o)?\.?\s*\d|\d[\d.]*\s*/\s*\d)', raw):
                    continue
            anio_raw = m.group(2)
            if anio_raw and len(anio_raw) == 3:
                # un año de 3 dígitos no es válido como año; se ignora el sufijo
                anio_raw = None
            if (fam == 'ley' and anio_raw is None
                    and not re.search(r'\bLey\s+N', raw, re.I)
                    and re.match(r'\.\s+[A-ZÁÉÍÓÚÑ¿¡]', texto[m.end():m.end() + 8])):
                # «…cumplir la Ley 1. Cada Estado…»: el punto cierra una frase,
                # no es una cita a la Ley N° 1.
                continue
            salida.append({
                'familia': fam,
                'numero': normalizar_numero(m.group(1)),
                'anio_raw': anio_raw,
                'inicio': m.start(),
                'fin': m.end(),
                'texto': raw,
            })
    for m in RE_CONSTITUCION.finditer(texto):
        salida.append({
            'familia': 'constitucion',
            'numero': 'nacional',
            'anio_raw': '1992',
            'inicio': m.start(),
            'fin': m.end(),
            'texto': m.group(0).strip(),
        })
    # Resolver solapamientos: gana la mención que empieza antes y es más larga
    # (p. ej. «Decreto-Ley N° 15» gana a «Ley N° 15»).
    salida.sort(key=lambda x: (x['inicio'], -(x['fin'] - x['inicio'])))
    vistas = set()
    limpias = []
    for x in salida:
        k = (x['familia'], x['numero'], x['inicio'])
        if k in vistas:
            continue
        if limpias and x['inicio'] < limpias[-1]['fin']:
            continue
        vistas.add(k)
        limpias.append(x)
    return limpias


def resolver_clave(mencion: dict, indice_catalogo: dict):
    """Devuelve (clave, resuelta_por_catalogo)."""
    fam = mencion['familia']
    num = mencion['numero']
    anio_raw = mencion['anio_raw']
    if fam == 'constitucion':
        clave = 'constitucion:1992'
        return clave, bool(indice_catalogo.get(clave))
    prefijo = f'{fam}:{num}:'
    claves_catalogo = [k for k in indice_catalogo if k.startswith(prefijo)]
    if not anio_raw:
        if len(claves_catalogo) == 1:
            return claves_catalogo[0], True
        return f'{prefijo}?', False
    if len(anio_raw) == 4:
        clave = prefijo + anio_raw
        return clave, clave in indice_catalogo
    # año de dos dígitos: intentar resolver contra el catálogo por sufijo
    candidatas = [k for k in claves_catalogo if k.rsplit(':', 1)[1].endswith(anio_raw)]
    if len(candidatas) == 1:
        return candidatas[0], True
    anio = normalizar_anio_pivote(int(anio_raw))
    clave = prefijo + anio
    return clave, clave in indice_catalogo


def contexto(texto: str, inicio: int, fin: int, radio: int = 130) -> str:
    a = max(0, inicio - radio)
    b = min(len(texto), fin + radio)
    frag = texto[a:b]
    frag = re.sub(r'\s+', ' ', frag).strip()
    if a > 0:
        frag = '…' + frag
    if b < len(texto):
        frag = frag + '…'
    return frag


def recolectar_documentos():
    docs = []
    for root, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in sorted(files):
            if not f.endswith('.md') or f == 'README.md':
                continue
            p = os.path.join(root, f)
            rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
            if rel.split('/')[0] not in FUEROS_ORDEN:
                continue
            fm, body, _enc, _ext = parse_doc(p)
            docs.append({
                'ruta': rel,
                'fuero': rel.split('/')[0],
                'subcategoria': rel.split('/')[1] if len(rel.split('/')) > 2 else '',
                'fm': fm,
                'body': body,
            })

    def sort_key(d):
        f = FUEROS_ORDEN.index(d['fuero']) if d['fuero'] in FUEROS_ORDEN else 99
        return (f, d['subcategoria'], d['ruta'])

    docs.sort(key=sort_key)
    return docs


def generar():
    docs = recolectar_documentos()

    # 1) Catálogo de normas declaradas en el frontmatter (numero_norma)
    catalogo = {}          # clave -> {'clave', 'documentos': [...]}
    for d in docs:
        num_norma = str(d['fm'].get('numero_norma', ''))
        for m in extraer_menciones(num_norma):
            if m['familia'] == 'constitucion':
                clave = 'constitucion:1992'
            else:
                fam, num, anio_raw = m['familia'], m['numero'], m['anio_raw']
                if anio_raw is None:
                    # sin año en la declaración: no se resuelve como norma del catálogo
                    continue
                if len(anio_raw) == 4:
                    anio = anio_raw
                else:
                    anio = normalizar_anio_pivote(int(anio_raw))
                clave = f'{fam}:{num}:{anio}'
            catalogo.setdefault(clave, {'clave': clave, 'documentos': []})
            if d['ruta'] not in catalogo[clave]['documentos']:
                catalogo[clave]['documentos'].append(d['ruta'])

    # 2) Citas en el cuerpo de cada documento
    normas = {}       # clave -> {clave, citada_por: [...], menciones}
    documentos = {}
    total_menciones = 0

    for d in docs:
        ruta = d['ruta']
        body = d['body']
        propios = {
            (m['familia'], m['numero'])
            for m in extraer_menciones(str(d['fm'].get('numero_norma', '')))
        }
        por_clave = {}   # clave -> {menciones, contextos, resuelta}
        for m in extraer_menciones(body):
            clave, resuelta = resolver_clave(m, catalogo)
            destinos = catalogo.get(clave, {}).get('documentos', [])
            # Auto-referencia: el documento es uno de los que contienen la norma
            # (su propio título, encabezado o guía): no es una cita externa.
            if resuelta and ruta in destinos:
                continue
            # Cita sin año que corresponde al número de la propia norma del
            # documento (p. ej. el título «LEY Nº 1 / APRUEBA…»): no es una arista.
            if not resuelta and (m['familia'], m['numero']) in propios:
                continue
            item = por_clave.setdefault(clave, {
                'menciones': 0, 'contextos': [], 'resuelta': resuelta,
            })
            item['menciones'] += 1
            total_menciones += 1
            if len(item['contextos']) < 2:
                ctx = contexto(body, m['inicio'], m['fin'])
                if ctx not in item['contextos']:
                    item['contextos'].append(ctx)

        refs = []
        destinos_doc = set()
        for clave in sorted(por_clave, key=lambda k: (-por_clave[k]['menciones'], k)):
            item = por_clave[clave]
            destinos = catalogo.get(clave, {}).get('documentos', [])
            for dst in destinos:
                destinos_doc.add(dst)
            refs.append({
                'clave': clave,
                'etiqueta': etiqueta_clave(clave),
                'menciones': item['menciones'],
                'resuelta': item['resuelta'],
                'documentos_destino': destinos,
                'contextos': item['contextos'],
            })
            nodo = normas.setdefault(clave, {
                'clave': clave,
                'etiqueta': etiqueta_clave(clave),
                'familia': clave.split(':')[0],
                'numero': clave.split(':')[1] if clave.startswith('constitucion:') is False else 'nacional',
                'anio': clave.split(':')[2] if len(clave.split(':')) > 2 else '',
                'resuelta': item['resuelta'],
                'documentos': destinos,
                'menciones': 0,
                'citada_por': [],
            })
            nodo['menciones'] += item['menciones']
            nodo['citada_por'].append({
                'ruta': ruta,
                'menciones': item['menciones'],
                'contextos': item['contextos'],
            })

        documentos[ruta] = {
            'fuero': d['fuero'],
            'subcategoria': d['subcategoria'],
            'titulo': d['fm'].get('titulo', ''),
            'tipo': d['fm'].get('tipo', ''),
            'numero_norma': d['fm'].get('numero_norma', ''),
            'referencias': refs,
            'normas_citadas': len(refs),
            'menciones': sum(r['menciones'] for r in refs),
            'documentos_destino': sorted(destinos_doc),
        }

    for n in normas.values():
        n['citada_por'].sort(key=lambda x: (-x['menciones'], x['ruta']))

    top_citadas = sorted(
        (n for n in normas.values() if n['resuelta']),
        key=lambda n: (-n['menciones'], -len(n['citada_por']), n['clave']),
    )[:30]
    top_no_resueltas = sorted(
        (n for n in normas.values() if not n['resuelta']),
        key=lambda n: (-n['menciones'], n['clave']),
    )[:30]

    payload = {
        'meta': {
            'titulo': 'LESGILACION_PARAGUAYA_ZETTI — Grafo de referencias normativas',
            'descripcion': 'Aristas documento → norma citada (y norma → documentos que la '
                           'contienen) extraídas de citas literales del cuerpo de los '
                           'documentos. Solo incluye referencias explícitas; no infiere '
                           'relaciones implícitas ni temas.',
            'criterio': 'Citas con número/año (Ley, Acordada, Resolución, Decreto, '
                        'Acuerdo y Sentencia, Auto Interlocutorio) y la mención literal '
                        '«Constitución Nacional». Los años de dos dígitos se resuelven '
                        'contra el catálogo del acervo; si no, se aplica pivote 30 '
                        '(30-99 → 19xx, 00-29 → 20xx). Las citas sin año se resuelven '
                        'solo si el número es único en el catálogo.',
            'total_documentos': len(documentos),
            'total_normas_citadas': len(normas),
            'total_normas_resueltas': sum(1 for n in normas.values() if n['resuelta']),
            'total_normas_no_resueltas': sum(1 for n in normas.values() if not n['resuelta']),
            'total_menciones': total_menciones,
            'top_citadas': [
                {
                    'clave': n['clave'], 'etiqueta': n['etiqueta'],
                    'menciones': n['menciones'],
                    'documentos_citantes': len(n['citada_por']),
                    'documentos': n['documentos'],
                }
                for n in top_citadas
            ],
            'top_no_resueltas': [
                {
                    'clave': n['clave'], 'etiqueta': n['etiqueta'],
                    'menciones': n['menciones'],
                    'documentos_citantes': len(n['citada_por']),
                }
                for n in top_no_resueltas
            ],
        },
        'normas': {k: normas[k] for k in sorted(normas)},
        'documentos': documentos,
    }
    json_content = json.dumps(payload, ensure_ascii=False, indent=1) + '\n'
    md = generar_md(payload, docs)
    return json_content, md, payload


def _tabla_top(L, filas):
    L.append('| # | Norma | Menciones | Documentos que la citan | Documentos que la contienen |')
    L.append('|---:|---|---:|---:|---:|')
    for i, f in enumerate(filas, 1):
        L.append(f'| {i} | {f["etiqueta"]} | {f["menciones"]} | '
                 f'{f["documentos_citantes"]} | {f["documentos"]} |')
    L.append('')


def generar_md(payload, docs):
    meta = payload['meta']
    normas = payload['normas']
    documentos = payload['documentos']
    L = []
    L.append('# Grafo de referencias normativas del acervo')
    L.append('')
    L.append('> Generado automáticamente por `scripts/generar_grafo.py`. Las aristas '
             'salen de citas literales del cuerpo de los documentos; no se infieren '
             'relaciones implícitas. El dato completo (con contextos verificables) está '
             'en [`docs/grafo-referencias.json`](grafo-referencias.json).')
    L.append('')
    L.append(f'- **Documentos analizados:** {meta["total_documentos"]}')
    L.append(f'- **Normas citadas distintas:** {meta["total_normas_citadas"]} '
             f'({meta["total_normas_resueltas"]} presentes en el acervo, '
             f'{meta["total_normas_no_resueltas"]} externas o no resueltas)')
    L.append(f'- **Menciones contabilizadas:** {meta["total_menciones"]}')
    L.append('')
    L.append('## Normas más citadas (presentes en el acervo)')
    L.append('')
    filas = []
    for t in meta['top_citadas']:
        filas.append({
            'etiqueta': t['etiqueta'], 'menciones': t['menciones'],
            'documentos_citantes': t['documentos_citantes'],
            'documentos': len(t['documentos']),
        })
    _tabla_top(L, filas)

    L.append('## Normas citadas que no están en el acervo (o no se pudieron resolver)')
    L.append('')
    if meta['top_no_resueltas']:
        L.append('| # | Cita | Menciones | Documentos que la citan |')
        L.append('|---:|---|---:|---:|')
        for i, t in enumerate(meta['top_no_resueltas'], 1):
            L.append(f'| {i} | {t["etiqueta"]} | {t["menciones"]} | {t["documentos_citantes"]} |')
        L.append('')
    else:
        L.append('No hay citas sin resolver.')
        L.append('')

    L.append('## Documentos con más referencias salientes')
    L.append('')
    top_docs = sorted(documentos.items(), key=lambda kv: (-kv[1]['menciones'], kv[0]))[:25]
    L.append('| # | Documento | Fuero | Normas citadas | Menciones |')
    L.append('|---:|---|---|---:|---:|')
    for i, (ruta, d) in enumerate(top_docs, 1):
        titulo = d['titulo'].replace('|', '\\|')
        L.append(f'| {i} | {titulo} {md_link(ruta, "ver")} | {d["fuero"]} | '
                 f'{d["normas_citadas"]} | {d["menciones"]} |')
    L.append('')

    L.append('## Cómo leer el grafo')
    L.append('')
    L.append('- `normas[clave]`: nodo de norma citada. `documentos` lista los archivos del '
             'acervo que contienen esa norma según su `numero_norma`; `citada_por` lista '
             'los documentos que la citan, con `menciones` y hasta 2 `contextos` literales.')
    L.append('- `documentos[ruta]`: nodo de documento. `referencias` contiene las normas '
             'que cita, con `documentos_destino` ya resueltos; `documentos_destino` es la '
             'unión de todos los destinos.')
    L.append('- Las citas marcadas `resuelta: false` son menciones reales a normas que no '
             'tienen documento en el acervo (por ejemplo, leyes derogadas o no incorporadas).')
    L.append('- No se incluyen citas a artículos aislados sin la ley («art. 5»), ni '
             'listas plurales («Leyes Nº 6/90, 3/91…») que no siguen el patrón '
             'singular «Ley N° …».')
    L.append('- Las menciones de un documento a la norma que él mismo contiene (su '
             'título o encabezado) no cuentan como cita externa: la relación '
             'norma → documentos que la contienen ya está en `normas[clave].documentos`.')
    L.append('')
    L.append('## Generar y verificar')
    L.append('')
    L.append('```bash')
    L.append('python3 scripts/generar_grafo.py          # regenera este .md y el .json')
    L.append('python3 scripts/generar_grafo.py --check  # falla si están desactualizados')
    L.append('```')
    L.append('')
    return '\n'.join(L) + '\n'


def main():
    check = '--check' in sys.argv
    json_content, md, payload = generar()
    os.makedirs(DOCS, exist_ok=True)
    changed = []
    for path, content in ((GRAFO_FILE, json_content), (GRAFO_MD, md)):
        old = open(path, encoding='utf-8').read() if os.path.exists(path) else ''
        if old != content:
            changed.append(os.path.relpath(path, ROOT))
            if not check:
                with open(path, 'w', encoding='utf-8') as fh:
                    fh.write(content)
    meta = payload['meta']
    print(f'Documentos analizados: {meta["total_documentos"]}')
    print(f'Normas citadas: {meta["total_normas_citadas"]} '
          f'(resueltas {meta["total_normas_resueltas"]}, '
          f'no resueltas {meta["total_normas_no_resueltas"]})')
    print(f'Menciones: {meta["total_menciones"]}')
    if changed:
        print(('A actualizar: ' if check else 'Actualizados: ') + ', '.join(changed))
    else:
        print('Grafo ya actualizado (sin cambios).')
    if check and changed:
        sys.exit(1)


if __name__ == '__main__':
    main()
