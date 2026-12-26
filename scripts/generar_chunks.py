#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generar_chunks.py — Trocea el acervo en fragmentos (chunks) jurídicos con
jerarquía y metadatos, inspirado en el Title Chunker de RAGFlow.

Objetivo: que una IA (o un motor RAG como RAGFlow) recupere artículos y
secciones completos, con su ruta de encabezados y metadatos, sin inventar
contenido: el texto de cada chunk es una porción literal del documento.

Reglas de troceado:
  - Si el documento tiene artículos (``**Art. 5.-**``, ``Artículo 5°.-``,
    ``**Artículo I**``, etc.), cada artículo es un chunk. Los marcadores
    no-negrita solo se aceptan si son un estilo relevante del documento
    (>= 10 % de sus marcadores), para no partir artículos que citan textos
    reformados (p. ej. «Art. 1.050.» dentro de una ley modificatoria).
  - El contenido anterior al primer artículo y las secciones posteriores se
    trocean por encabezados Markdown (H2-H6) / etiquetas de sección
    (LIBRO, TÍTULO, CAPÍTULO, SECCIÓN).
  - Los documentos sin artículos (jurisprudencia, doctrina, índices) se
    trocean por encabezados.
  - Cada chunk conserva la ruta jerárquica (``jerarquia``) vigente al inicio
    del fragmento y los metadatos normalizados del documento.
  - Los fragmentos mayores que MAX_CARACTERES se dividen en partes con
    solapamiento, indicando ``parte`` y ``partes``.

Salidas:
  docs/corpus-chunks.jsonl    → un chunk JSON por línea (para IA / RAGFlow)
  docs/chunks-estadisticas.md → resumen legible de la troceada

Uso:
  python3 scripts/generar_chunks.py
  python3 scripts/generar_chunks.py --check   # no escribe; exit 1 si hay cambios
"""
from __future__ import annotations

import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generar_indice import (  # noqa: E402
    FUEROS_ORDEN, ROOT, SKIP_DIRS, extraer_palabras_clave, parse_doc, slugify,
)


def parse_document(path: str, rel: str):
    fm, body, encabezados, extracto = parse_doc(path)
    palabras_clave = extraer_palabras_clave(fm, body, rel)
    return fm, body, encabezados, extracto, palabras_clave

DOCS = os.path.join(ROOT, 'docs')
CHUNKS_FILE = os.path.join(DOCS, 'corpus-chunks.jsonl')
STATS_FILE = os.path.join(DOCS, 'chunks-estadisticas.md')

MAX_CARACTERES = 6000
SOLAPAMIENTO = 300

RE_HEADING = re.compile(r'^(#{1,6})\s+(.+?)\s*$')
RE_BOLD_ART = re.compile(
    r'^\*\*\s*(?:Art\.?|Artículo)\s*(\d[\d.]*)\s*[°ºo]?\s*(bis|ter|quáter|quater)?\s*'
    r'(?:\([^)]{1,100}\))?\s*(?:[.\-–—:)]|\*\*)',
    re.I,
)
RE_ROMAN_ART = re.compile(
    r'^\*\*\s*(?:Art\.?|Artículo)\s*([IVXLCDM]+)\s*'
    r'(?:\([^)]{1,100}\))?\s*(?:[.\-–—:)]|\*\*)',
    re.I,
)
RE_PLAIN_ART = re.compile(
    r'^(?:Art\.?|Artículo)\s*(\d[\d.]*)\s*[°ºo]?\s*(bis|ter|quáter|quater)?\s*'
    r'(?:\([^)]{1,100}\))?\s*(?:[.\-–—:)]|$)',
    re.I,
)
_ORDINAL = (
    r'(?:[IVXLCDM]+|\d+|PRIMERO|SEGUNDO|TERCERO|CUARTO|QUINTO|SEXTO|'
    r'S[ÉE]PTIMO|SEPTIMO|OCTAVO|NOVENO|D[ÉE]CIMO|DECIMO|'
    r'[ÚU]NICO|UNICO|PRELIMINAR|FINAL)'
)
RE_SECTION = re.compile(
    r'^(LIBRO|T[ÍI]TULO|TITULO|CAP[ÍI]TULO|CAPITULO|SECCI[ÓO]N|SECCION)\s+'
    r'(' + _ORDINAL + r')\b(?:\s*[-–—:.]\s*(.*))?$',
    re.I,
)
RE_BARE_SECTION_HEADING = re.compile(
    r'^(LIBRO|T[ÍI]TULO|TITULO|CAP[ÍI]TULO|CAPITULO|SECCI[ÓO]N|SECCION)\s+'
    r'(' + _ORDINAL + r')\s*$',
    re.I,
)
SECTION_LEVEL = {
    'LIBRO': 1, 'TITULO': 2, 'TÍTULO': 2, 'CAPITULO': 3, 'CAPÍTULO': 3,
    'SECCION': 4, 'SECCIÓN': 4,
}
RE_RULE = re.compile(r'^([-*_])\1{2,}\s*$')
RE_BLOCK_START = ('|', '>', '<', '- ', '* ', '+ ')


def _es_subtitulo(s: str) -> bool:
    """Heurística conservadora para el título de una sección en la línea
    siguiente a «TÍTULO I» / «CAPÍTULO II» (p. ej. «DISPOSICIONES GENERALES»)."""
    if not s or len(s) > 100:
        return False
    if s.startswith(RE_BLOCK_START) or s.startswith('#') or s.startswith('**Art'):
        return False
    if s.endswith(('.', ':', ';', '?', '!')):
        return False
    letras = [c for c in s if c.isalpha()]
    if not letras:
        return False
    mayus = sum(1 for c in letras if c.isupper()) / len(letras)
    if mayus >= 0.8:
        return True
    palabras = s.split()
    if len(palabras) == 1:
        return len(s) >= 3 and s[0].isupper() and all(c.isalpha() or c in "-'" for c in s)
    return len(palabras) <= 12 and s[0].isupper()


def detectar_marcadores(lineas):
    """Devuelve {indice_linea: etiqueta_articulo} con los marcadores válidos."""
    bold, roman, plain = {}, {}, {}
    for i, line in enumerate(lineas):
        s = line.strip()
        if not s or line.startswith(('\t', '>', '|', '“', '"')):
            continue
        if s.startswith('**'):
            m = RE_BOLD_ART.match(s)
            if m:
                etiqueta = m.group(1)
                if m.group(2):
                    etiqueta += ' ' + m.group(2).lower()
                bold[i] = etiqueta
                continue
            m = RE_ROMAN_ART.match(s)
            if m:
                roman[i] = m.group(1).upper()
                continue
        if line != line.lstrip():
            continue
        m = RE_PLAIN_ART.match(line)
        if m:
            etiqueta = m.group(1)
            if m.group(2):
                etiqueta += ' ' + m.group(2).lower()
            plain[i] = etiqueta
    # Si el documento usa marcadores en negrita y los de texto plano son
    # anómalos (p. ej. una sola cita de «Art. 1.050.» dentro de otra ley),
    # se descartan los planos.
    total = len(bold) + len(roman) + len(plain)
    if (bold or roman) and plain and (len(plain) / total) < 0.10:
        plain = {}
    marcadores = {}
    marcadores.update(plain)
    marcadores.update(bold)
    marcadores.update(roman)
    return marcadores


def dividir_texto(texto: str, max_chars: int = MAX_CARACTERES, overlap: int = SOLAPAMIENTO):
    """Divide un texto largo por párrafos/líneas con solapamiento."""
    if len(texto) <= max_chars:
        return [texto]
    piezas = []
    n = len(texto)
    start = 0
    while start < n:
        end = min(start + max_chars, n)
        if end < n:
            minimo = start + max_chars * 0.5
            corte = texto.rfind('\n\n', start, end)
            if corte <= minimo:
                corte = texto.rfind('\n', start, end)
            if corte > minimo:
                end = corte
        pieza = texto[start:end].strip()
        if pieza:
            piezas.append(pieza)
        if end >= n:
            break
        nuevo = max(end - overlap, start + 1)
        nl = texto.find('\n', nuevo, end)
        if nl != -1:
            nuevo = nl + 1
        if nuevo <= start:
            nuevo = end
        start = nuevo
    return piezas


def limpiar_lineas(lineas):
    limpias = []
    for l in lineas:
        s = l.strip()
        if RE_RULE.match(s):
            continue
        limpias.append(l.rstrip())
    # recortar vacías al inicio/fin
    while limpias and not limpias[0].strip():
        limpias.pop(0)
    while limpias and not limpias[-1].strip():
        limpias.pop()
    return limpias


def trocear_documento(fm, body, rel, doc_id, palabras_clave):
    """Devuelve (lista de especificaciones de chunk, jerarquía usada)."""
    lineas = body.split('\n')
    marcadores = detectar_marcadores(lineas)
    doc_tiene_articulos = bool(marcadores)

    md_stack = {}
    plain_stack = {}
    visto_articulo = False
    seg_lineas = []
    seg_meta = {'articulo': None, 'jerarquia': []}

    especificaciones = []

    def jerarquia_actual():
        return ([md_stack[k] for k in sorted(md_stack)] +
                [plain_stack[k] for k in sorted(plain_stack)])

    def cerrar():
        nonlocal seg_lineas, seg_meta
        limpias = limpiar_lineas(seg_lineas)
        seg_lineas = []
        if not limpias:
            return
        texto = '\n'.join(limpias).strip()
        texto = re.sub(r'\n{3,}', '\n\n', texto)
        if not texto:
            return
        if seg_meta['articulo'] is not None:
            tipo_chunk = 'articulo'
        elif doc_tiene_articulos and not visto_articulo:
            tipo_chunk = 'preambulo'
        else:
            tipo_chunk = 'seccion'
        piezas = dividir_texto(texto)
        for idx, pieza in enumerate(piezas, 1):
            especificaciones.append({
                'tipo_chunk': tipo_chunk,
                'articulo': seg_meta['articulo'],
                'jerarquia': list(seg_meta['jerarquia']),
                'texto': pieza,
                'parte': idx,
                'partes': len(piezas),
            })

    i = 0
    n = len(lineas)
    while i < n:
        line = lineas[i]
        s = line.strip()
        mh = RE_HEADING.match(line)
        if mh:
            cerrar()
            nivel = len(mh.group(1))
            titulo_h = mh.group(2).strip()
            # Subtítulo opcional en la línea siguiente si el encabezado es
            # solo «TITULO I» / «CAPITULO II» / etc.
            if RE_BARE_SECTION_HEADING.match(titulo_h):
                j = i + 1
                while j < n and not lineas[j].strip():
                    j += 1
                if (j < n and j not in marcadores and not RE_HEADING.match(lineas[j])
                        and _es_subtitulo(lineas[j].strip())
                        and not RE_SECTION.match(lineas[j].strip())):
                    titulo_h = f'{titulo_h} — {lineas[j].strip()}'
                    i = j
            for k in [k for k in list(md_stack) if k >= nivel]:
                del md_stack[k]
            md_stack[nivel] = titulo_h
            seg_meta = {'articulo': None, 'jerarquia': jerarquia_actual()}
            i += 1
            continue

        if (line == line.lstrip() and s and len(s) <= 140
                and not s.startswith(('*', '>', '|', '-', '+', '#'))):
            ms = RE_SECTION.match(s)
            if ms:
                cerrar()
                nivel = SECTION_LEVEL[ms.group(1).upper()]
                etiqueta = f'{ms.group(1).upper()} {ms.group(2).upper()}'
                if ms.group(3):
                    etiqueta += f' — {ms.group(3).strip()}'
                else:
                    j = i + 1
                    while j < n and not lineas[j].strip():
                        j += 1
                    if (j < n and j not in marcadores and not RE_HEADING.match(lineas[j])
                            and _es_subtitulo(lineas[j].strip())):
                        etiqueta += f' — {lineas[j].strip()}'
                        i = j
                for k in [k for k in list(plain_stack) if k >= nivel]:
                    del plain_stack[k]
                plain_stack[nivel] = etiqueta
                seg_meta = {'articulo': None, 'jerarquia': jerarquia_actual()}
                i += 1
                continue

        if i in marcadores:
            cerrar()
            visto_articulo = True
            seg_meta = {'articulo': marcadores[i], 'jerarquia': jerarquia_actual()}
            seg_lineas = [line]
            i += 1
            continue

        seg_lineas.append(line)
        i += 1

    cerrar()

    # Ensamblar chunks finales
    chunks = []
    for idx, esp in enumerate(especificaciones, 1):
        chunks.append({
            'chunk_id': f'{doc_id}--c{idx:04d}',
            'doc_id': doc_id,
            'orden': idx,
            'ruta': rel,
            'titulo': fm.get('titulo', ''),
            'tipo': fm.get('tipo', ''),
            'fuero': rel.split('/')[0],
            'subcategoria': rel.split('/')[1] if len(rel.split('/')) > 2 else '',
            'numero_norma': fm.get('numero_norma', ''),
            'estado_vigencia': fm.get('estado_vigencia', ''),
            'tipo_chunk': esp['tipo_chunk'],
            'articulo': esp['articulo'],
            'jerarquia': esp['jerarquia'],
            'texto': esp['texto'],
            'caracteres': len(esp['texto']),
            'palabras': len(esp['texto'].split()),
            'parte': esp['parte'],
            'partes': esp['partes'],
            'palabras_clave': palabras_clave,
        })
    return chunks


def recolectar_docs():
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
            fm, body, _encabezados, _extracto, palabras_clave = parse_document(p, rel)
            rel_sin_ext = rel[:-3]
            doc_id = '__'.join(slugify(x) for x in rel_sin_ext.split('/'))
            docs.append({
                'id': doc_id, 'ruta': rel, 'fm': fm, 'body': body,
                'palabras_clave': palabras_clave,
                'subcategoria': rel.split('/')[1] if len(rel.split('/')) > 2 else '',
            })

    def sort_key(d):
        f = FUEROS_ORDEN.index(d['fuero']) if d['fuero'] in FUEROS_ORDEN else 99
        return (f, d['subcategoria'], d['ruta'])

    for d in docs:
        d['fuero'] = d['ruta'].split('/')[0]
    docs.sort(key=sort_key)
    return docs


def generar():
    docs = recolectar_docs()
    todos = []
    docs_sin_articulos = []
    for d in docs:
        chunks = trocear_documento(d['fm'], d['body'], d['ruta'], d['id'], d['palabras_clave'])
        if not any(c['tipo_chunk'] == 'articulo' for c in chunks):
            docs_sin_articulos.append(d['ruta'])
        todos.extend(chunks)

    lineas = [json.dumps(c, ensure_ascii=False, separators=(',', ':')) for c in todos]
    jsonl = '\n'.join(lineas) + '\n'
    stats = generar_estadisticas(docs, todos, docs_sin_articulos)
    return jsonl, stats, docs, todos


def _tabla(conteo, titulo, orden=None):
    L = [f'### {titulo}', '', '| Valor | Chunks |', '|---|---:|']
    claves = orden if orden is not None else sorted(conteo, key=lambda k: (-conteo[k], k))
    for k in claves:
        if k in conteo:
            L.append(f'| {k} | {conteo[k]} |')
    L.append('')
    return L


def generar_estadisticas(docs, chunks, docs_sin_articulos):
    por_tipo_chunk = {}
    por_fuero = {}
    por_tipo_doc = {}
    por_articulo = 0
    for c in chunks:
        por_tipo_chunk[c['tipo_chunk']] = por_tipo_chunk.get(c['tipo_chunk'], 0) + 1
        por_fuero[c['fuero']] = por_fuero.get(c['fuero'], 0) + 1
        por_tipo_doc[c['tipo']] = por_tipo_doc.get(c['tipo'], 0) + 1
        if c['tipo_chunk'] == 'articulo':
            por_articulo += 1

    tamanos = sorted(c['caracteres'] for c in chunks)
    def percentil(p):
        if not tamanos:
            return 0
        idx = min(len(tamanos) - 1, int(round((len(tamanos) - 1) * p)))
        return tamanos[idx]

    por_doc = {}
    for c in chunks:
        por_doc[c['ruta']] = por_doc.get(c['ruta'], 0) + 1
    top_docs = sorted(por_doc.items(), key=lambda kv: (-kv[1], kv[0]))[:10]

    L = []
    L.append('# Estadísticas del corpus troceado (chunks)')
    L.append('')
    L.append('> Generado automáticamente por `scripts/generar_chunks.py`. '
             'Cada chunk es una porción literal de un documento del acervo; '
             'no se agregó texto que no estuviera en el documento original.')
    L.append('')
    L.append(f'- **Documentos:** {len(docs)}')
    L.append(f'- **Chunks totales:** {len(chunks)}')
    L.append(f'- **Chunks de artículo:** {por_articulo}')
    L.append(f'- **Documentos sin marcadores de artículo** (troceados por encabezados): {len(docs_sin_articulos)}')
    L.append(f'- **Tamaño de chunk (caracteres):** mínimo {tamanos[0] if tamanos else 0}, '
             f'mediana {percentil(0.5)}, percentil 95 {percentil(0.95)}, máximo {tamanos[-1] if tamanos else 0}')
    L.append(f'- **Límite de troceado:** {MAX_CARACTERES} caracteres por chunk, '
             f'solapamiento {SOLAPAMIENTO} en cortes de textos largos.')
    L.append('')
    L.extend(_tabla(por_tipo_chunk, 'Chunks por tipo de fragmento',
                    ['articulo', 'seccion', 'preambulo']))
    L.extend(_tabla(por_fuero, 'Chunks por fuero', FUEROS_ORDEN))
    L.extend(_tabla(por_tipo_doc, 'Chunks por tipo de documento'))
    L.append('### Documentos con más chunks')
    L.append('')
    L.append('| Documento | Chunks |')
    L.append('|---|---:|')
    for ruta, n in top_docs:
        L.append(f'| {ruta} | {n} |')
    L.append('')
    L.append('### Documentos sin marcadores de artículo')
    L.append('')
    L.append('Se trocean por encabezados Markdown (H2-H6) o, si no los hay, '
             'por párrafos hasta el límite de caracteres. Son principalmente '
             'jurisprudencia, doctrina, índices y acordadas.')
    L.append('')
    L.append('| Documento |')
    L.append('|---|')
    for ruta in docs_sin_articulos:
        L.append(f'| {ruta} |')
    L.append('')
    return '\n'.join(L) + '\n'


def main():
    check = '--check' in sys.argv
    jsonl, stats, docs, chunks = generar()
    os.makedirs(DOCS, exist_ok=True)

    changed = []
    for path, content in ((CHUNKS_FILE, jsonl), (STATS_FILE, stats)):
        old = open(path, encoding='utf-8').read() if os.path.exists(path) else ''
        if old != content:
            changed.append(os.path.relpath(path, ROOT))
            if not check:
                with open(path, 'w', encoding='utf-8') as fh:
                    fh.write(content)

    print(f'Documentos troceados: {len(docs)}')
    print(f'Chunks generados: {len(chunks)}')
    if changed:
        print(('A actualizar: ' if check else 'Actualizados: ') + ', '.join(changed))
    else:
        print('Chunks ya actualizados (sin cambios).')
    if check and changed:
        sys.exit(1)


if __name__ == '__main__':
    main()
