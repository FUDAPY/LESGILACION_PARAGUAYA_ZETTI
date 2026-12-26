#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generar_indice.py — Genera los índices del acervo legislativo a partir del
frontmatter YAML de cada documento.

Salidas:
  docs/indice-busqueda.json  → índice máquina-legible (para IA / búsqueda)
  docs/indice-general.md     → tabla maestra de todos los documentos
  docs/indice-por-area.md    → índice agrupado por fuero y subcategoría

No inventa datos: todos los valores salen del frontmatter o del contenido
del documento (encabezados, primer párrafo, sección "Palabras clave").

Uso:
  python3 scripts/generar_indice.py
  python3 scripts/generar_indice.py --check   # no escribe; indica si hay cambios
"""
from __future__ import annotations

import datetime
import json
import os
import re
import sys
import unicodedata
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, 'docs')
SKIP_DIRS = {'.git', 'docs', 'scripts', '.github', 'node_modules'}

FUEROS_ORDEN = [
    'CIVIL Y COMERCIAL',
    'CONTENCIOSO ADMINISTRATIVO',
    'JUSTICIA DE PAZ',
    'LABORAL',
    'LEYES ESPECIALES Y TRANSVERSALES',
    'NIÑEZ Y ADOLESCENCIA',
    'PENAL',
    'SALA CONSTITUCIONAL',
    'TRIBUNAL DE CUENTAS',
]

TIPOS_ORDEN = [
    'LEY', 'CODIGO', 'CONSTITUCION NACIONAL', 'ACORDADA', 'JURISPRUDENCIA',
    'DOCTRINA', 'TRATADO INTERNACIONAL', 'RESOLUCION', 'OTRO',
]

ESTADOS_ORDEN = ['vigente', 'derogada', 'jurisprudencia', 'informativa', 'no_determinada']

STOPWORDS = {
    'ley', 'leyes', 'decreto', 'resolucion', 'acuerdo', 'sentencia', 'auto',
    'interlocutorio', 'indice', 'indices', 'codigo', 'codigos', 'paraguay',
    'paraguaya', 'paraguayo', 'nacional', 'texto', 'integro', 'guia',
    'estructura', 'como', 'consultar', 'base', 'jurisprudencia', 'csj',
    'sala', 'constitucional', 'civil', 'comercial', 'penal', 'laboral',
    'cuadro', 'plazos', 'procesales', 'relacionados', 'acordada', 'acordadas',
    'constitucion', 'tribunal', 'cuentas', 'justicia', 'paz', 'ninezh',
    'adolescencia', 'especiales', 'transversales', 'fuero', 'otros', 'otro',
    'libro', 'libros', 'del', 'las', 'los', 'por', 'para', 'con', 'sin',
    'sus', 'una', 'uno', 'sobre', 'entre', 'desde', 'hasta',
}

TIPOS_REQUERIDOS = [
    'titulo', 'tipo', 'fuero', 'numero_norma', 'fuente', 'url_fuente',
    'vigencia', 'estado_vigencia', 'actualizado',
]


def slugify(text: str) -> str:
    text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode()
    text = re.sub(r'[^A-Za-z0-9]+', '-', text).strip('-').lower()
    return text


def strip_accents(text: str) -> str:
    return unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode()


def md_link(rel_path: str, label: str) -> str:
    """Enlace Markdown relativo a docs/ con espacios codificados."""
    target = '../' + rel_path.replace(' ', '%20').replace('(', '%28').replace(')', '%29')
    return f'[{label}]({target})'


def parse_doc(path: str):
    text = open(path, encoding='utf-8').read()
    if not text.startswith('---\n'):
        raise ValueError(f'sin frontmatter: {path}')
    end = text.find('\n---', 3)
    fm = yaml.safe_load(text[4:end])
    body = text[end + 4:].lstrip('\n')

    # Encabezados H2/H3 (extraídos, sin inventar)
    encabezados = []
    for line in body.split('\n'):
        m = re.match(r'^#{2,3}\s+(.+?)\s*$', line)
        if m:
            encabezados.append(m.group(1).strip())
    encabezados = encabezados[:15]

    # Primer párrafo de texto plano (se saltea H1, tablas, listas, citas)
    extracto = ''
    para = []
    for line in body.split('\n'):
        s = line.strip()
        if s.startswith('#') or s.startswith('|') or s.startswith('>') \
                or s.startswith('<') or re.match(r'^[-*_]{3,}$', s):
            if para:
                break
            continue
        if s.startswith('- ') or s.startswith('* ') or re.match(r'^\d+\.\s', s):
            if para:
                break
            continue
        if not s:
            if para:
                break
            continue
        para.append(s)
    if para:
        extracto = ' '.join(para).strip()
        extracto = re.sub(r'\s+', ' ', extracto)
        if len(extracto) > 300:
            extracto = extracto[:297].rstrip() + '...'

    return fm, body, encabezados, extracto


def extraer_palabras_clave(fm: dict, body: str, rel_path: str):
    """Palabras clave deterministas: tokens del nombre de archivo + sección
    'Palabras clave' del documento si existe."""
    stem = os.path.splitext(os.path.basename(rel_path))[0]
    tokens = [t for t in re.split(r'[-_]+', stem) if t]
    kws = []
    for t in tokens:
        t = t.strip().lower()
        if not t or t.isdigit() or len(t) < 4 or t in STOPWORDS:
            continue
        if t not in kws:
            kws.append(t)

    # Sección "Palabras clave" del propio documento (si existe)
    m = re.search(r'^#{2,4}\s+Palabras clave[^\n]*\n+(.+?)(?:\n#|\Z)', body,
                  flags=re.MULTILINE | re.DOTALL)
    if m:
        chunk = m.group(1).strip().split('\n')[0]
        for tok in re.split(r'[;,]\s*', chunk):
            tok = tok.strip().strip('.').lower()
            if tok and 2 <= len(tok) <= 60 and tok not in kws:
                kws.append(tok)
    return kws[:30]


def recolectar():
    docs = []
    for root, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in sorted(files):
            if not f.endswith('.md') or f == 'README.md':
                continue
            p = os.path.join(root, f)
            rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
            # Solo se indexan documentos dentro de los 9 fueros del acervo
            # (README.md, CHANGELOG.md y otros archivos raíz quedan excluidos).
            if rel.split('/')[0] not in FUEROS_ORDEN:
                continue
            fm, body, encabezados, extracto = parse_doc(p)
            parts = rel.split('/')
            fuero = parts[0]
            subcategoria = parts[1] if len(parts) > 2 else ''
            rel_sin_ext = rel[:-3]
            doc_id = '__'.join(slugify(x) for x in rel_sin_ext.split('/'))
            palabras_clave = extraer_palabras_clave(fm, body, rel)
            busqueda = ' '.join([
                fm.get('titulo', ''), fm.get('numero_norma', ''),
                fm.get('fuero', ''), subcategoria, fm.get('tipo', ''),
                fm.get('estado_vigencia', ''),
                ' '.join(palabras_clave), ' '.join(encabezados),
            ])
            busqueda = re.sub(r'\s+', ' ', strip_accents(busqueda)).lower().strip()
            docs.append({
                'id': doc_id,
                'ruta': rel,
                'titulo': fm.get('titulo', ''),
                'tipo': fm.get('tipo', ''),
                'fuero': fuero,
                'subcategoria': subcategoria,
                'numero_norma': fm.get('numero_norma', ''),
                'fuente': fm.get('fuente', ''),
                'url_fuente': fm.get('url_fuente', ''),
                'vigencia': fm.get('vigencia', ''),
                'estado_vigencia': fm.get('estado_vigencia', ''),
                'actualizado': str(fm.get('actualizado', '')),
                'palabras_clave': palabras_clave,
                'encabezados': encabezados,
                'extracto': extracto,
                'busqueda': busqueda,
            })

    def sort_key(d):
        f = FUEROS_ORDEN.index(d['fuero']) if d['fuero'] in FUEROS_ORDEN else 99
        return (f, d['subcategoria'], d['ruta'])

    docs.sort(key=sort_key)
    return docs


def contar(docs, campo):
    c = {}
    for d in docs:
        c[d[campo]] = c.get(d[campo], 0) + 1
    return c


def escribir_si_cambia(path: str, content: str, check: bool):
    old = ''
    if os.path.exists(path):
        old = open(path, encoding='utf-8').read()
    if old == content:
        return False
    if not check:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write(content)
    return True


def generar_json(docs):
    por_fuero = contar(docs, 'fuero')
    por_tipo = contar(docs, 'tipo')
    por_estado = contar(docs, 'estado_vigencia')
    payload = {
        'meta': {
            'titulo': 'LESGILACION_PARAGUAYA_ZETTI — Índice de búsqueda',
            'descripcion': 'Índice máquina-legible del acervo legislativo paraguayo. '
                           'Cada item apunta a un documento Markdown con frontmatter YAML.',
            'generado': datetime.date.today().isoformat(),
            'total': len(docs),
            'campos': TIPOS_REQUERIDOS,
            'vocabulario_tipo': TIPOS_ORDEN,
            'vocabulario_estado_vigencia': ESTADOS_ORDEN,
            'vocabulario_fuero': sorted(por_fuero),
            'uso': 'Filtrar por fuero/tipo/estado_vigencia y buscar en el campo "busqueda" '
                   '(texto normalizado, sin acentos, en minúsculas).',
        },
        'por_fuero': {f: por_fuero.get(f, 0) for f in FUEROS_ORDEN if f in por_fuero},
        'por_tipo': {t: por_tipo.get(t, 0) for t in TIPOS_ORDEN if t in por_tipo},
        'por_estado_vigencia': {e: por_estado.get(e, 0) for e in ESTADOS_ORDEN if e in por_estado},
        'documentos': docs,
    }
    return json.dumps(payload, ensure_ascii=False, indent=1) + '\n'


def generar_js_bundle(docs, json_content):
    """Bundle JS del índice (permite abrir public/search.html incluso vía file://)."""
    return ('// Generado automáticamente por scripts/generar_indice.py — no editar a mano.\n'
            'window.INDICE_DATA = ' + json_content.rstrip('\n') + ';\n')


def generar_md_general(docs):
    L = []
    L.append('# Índice General del Acervo Legislativo Paraguayo')
    L.append('')
    L.append(f'> Generado automáticamente por `scripts/generar_indice.py` — '
             f'{len(docs)} documentos. No editar a mano; regenerar con el script.')
    L.append('')
    L.append('| # | Título | Tipo | Fuero | Número / norma | Estado | Documento |')
    L.append('|---|---|---|---|---|---|---|')
    for i, d in enumerate(docs, 1):
        titulo = d['titulo'].replace('|', '\\|')
        numero = d['numero_norma'].replace('|', '\\|')
        link = md_link(d['ruta'], 'abrir')
        L.append(f'| {i} | {titulo} | {d["tipo"]} | {d["fuero"]} | {numero} | {d["estado_vigencia"]} | {link} |')
    L.append('')
    return '\n'.join(L) + '\n'


FUERO_DESCRIPCION = {
    'CIVIL Y COMERCIAL': 'Códigos de fondo y forma, leyes sustantivas y procesales, acordadas, jurisprudencia de la Sala Civil CSJ y tratados de derecho mercantil internacional.',
    'CONTENCIOSO ADMINISTRATIVO': 'Ley de Procedimiento Contencioso Administrativo, Ley Nº 6715/2021 de Procedimientos Administrativos, régimen tributario, contratación pública y precedentes.',
    'JUSTICIA DE PAZ': 'Ley Nº 6059/2018 de ampliación de competencias, juicios de menor cuantía, violencia doméstica (Ley Nº 1600/2000), acordadas e instructivos procesales.',
    'LABORAL': 'Código del Trabajo (Ley Nº 213/1993 y Ley Nº 496/1995), Código Procesal Laboral (Ley Nº 742/1961), seguridad social, convenios OIT y jurisprudencia especializada.',
    'LEYES ESPECIALES Y TRANSVERSALES': 'Protección integral de la mujer, infancia y violencia laboral, estatuto agrario, derecho ambiental, delitos informáticos, marcas, tránsito, régimen electoral y financiero.',
    'NIÑEZ Y ADOLESCENCIA': 'Código de la Niñez y la Adolescencia (Ley Nº 1680/2001), medidas de protección, alimentos, régimen de adopción, tratados internacionales y acordadas CSJ.',
    'PENAL': 'Código Penal (Ley Nº 1160/1997 y reformas), Código Procesal Penal (Ley Nº 1286/1998), órganos jurisdiccionales (Garantías, Sentencia, Ejecución), jurisprudencia y tratados.',
    'SALA CONSTITUCIONAL': 'Constitución Nacional de 1992 (texto íntegro), reglamentación del Hábeas Corpus y Amparo, Acuerdos y Sentencias vinculantes, medidas cautelares y doctrina constitucional.',
    'TRIBUNAL DE CUENTAS': 'Ley Nº 1462/1935, Código de Organización Judicial (reformas Ley Nº 2248/2003 y Ley Nº 7543/2025), control de rendición de cuentas públicas, precedentes y CGR.',
}


def generar_md_libros(docs):
    """Catálogo de los 'libros' paraguayos del acervo: los 9 fueros/áreas."""
    por_fuero = contar(docs, 'fuero')
    L = []
    L.append('# Los "libros" de la legislación paraguaya en este acervo')
    L.append('')
    L.append('> Cada **fuero / área** funciona como un *libro* temático del acervo. '
             'Abajo se describe qué contiene cada uno según el README del repositorio, '
             'cuántos documentos aporta y cuáles son sus subcategorías.')
    L.append('')
    L.append('| Libro (fuero) | Qué contiene | Documentos |')
    L.append('|---|---|---:|')
    for fuero in FUEROS_ORDEN:
        if not por_fuero.get(fuero):
            continue
        desc = FUERO_DESCRIPCION.get(fuero, '').replace('|', '\\|')
        L.append(f'| **{fuero}** | {desc} | {por_fuero[fuero]} |')
    L.append(f'| **Total** | | **{len(docs)}** |')
    L.append('')

    L.append('## Códigos y textos fundamentales')
    L.append('')
    for fuero in FUEROS_ORDEN:
        fd = [d for d in docs if d['fuero'] == fuero and d['tipo'] in ('CODIGO', 'CONSTITUCION NACIONAL')]
        if not fd:
            continue
        L.append(f'### {fuero}')
        L.append('')
        for d in fd:
            L.append(f'- **{d["titulo"]}** — {d["numero_norma"]} — {md_link(d["ruta"], "ver")}')
        L.append('')

    L.append('## Detalle por libro y subcategoría')
    L.append('')
    for fuero in FUEROS_ORDEN:
        fd = [d for d in docs if d['fuero'] == fuero]
        if not fd:
            continue
        L.append(f'### {fuero} ({len(fd)})')
        L.append('')
        subs = []
        for d in fd:
            if d['subcategoria'] and d['subcategoria'] not in subs:
                subs.append(d['subcategoria'])
        for sub in subs:
            sd = [d for d in fd if d['subcategoria'] == sub]
            L.append(f'- **{sub}** ({len(sd)}): ' +
                     ', '.join(f'{x["titulo"]} [{md_link(x["ruta"], "ver")}]' for x in sd))
        L.append('')
    return '\n'.join(L) + '\n'


def generar_md_palabras_clave(docs):
    """Glosario de palabras clave usadas en el acervo (derivadas de nombres de
    archivo y de las secciones 'Palabras clave' de cada documento)."""
    freq = {}
    for d in docs:
        for kw in d.get('palabras_clave', []):
            freq.setdefault(kw, set()).add(d['id'])
    items = sorted(freq.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    L = []
    L.append('# Palabras clave universales del acervo')
    L.append('')
    L.append(f'> Generado automáticamente por `scripts/generar_indice.py`. '
             f'{len(items)} términos extraídos de los nombres de archivo y de las '
             f'secciones "Palabras clave" de los documentos. No hay términos inventados.')
    L.append('')
    L.append('| Término | Documentos |')
    L.append('|---|---:|')
    for kw, ids in items:
        L.append(f'| `{kw}` | {len(ids)} |')
    L.append('')
    return '\n'.join(L) + '\n'


def generar_md_areas(docs):
    L = []
    L.append('# Índice por Área (Fueros y Subcategorías)')
    L.append('')
    L.append(f'> Generado automáticamente por `scripts/generar_indice.py` — {len(docs)} documentos.')
    L.append('')
    por_fuero = contar(docs, 'fuero')
    for fuero in FUEROS_ORDEN:
        fd = [d for d in docs if d['fuero'] == fuero]
        if not fd:
            continue
        L.append(f'## {fuero} ({len(fd)} documentos)')
        L.append('')
        subs = []
        for d in fd:
            if d['subcategoria'] and d['subcategoria'] not in subs:
                subs.append(d['subcategoria'])
        for sub in subs:
            sd = [d for d in fd if d['subcategoria'] == sub]
            L.append(f'### {sub} ({len(sd)})')
            L.append('')
            for d in sd:
                titulo = d['titulo']
                L.append(f'- **{titulo}** — `{d["tipo"]}` — {d["numero_norma"]} — '
                         f'estado: `{d["estado_vigencia"]}` — {md_link(d["ruta"], "ver")}')
            L.append('')
    L.append('## Resumen numérico')
    L.append('')
    L.append('| Fuero | Documentos |')
    L.append('|---|---:|')
    for fuero in FUEROS_ORDEN:
        if por_fuero.get(fuero):
            L.append(f'| {fuero} | {por_fuero[fuero]} |')
    L.append(f'| **Total** | **{len(docs)}** |')
    L.append('')
    return '\n'.join(L) + '\n'


def main():
    check = '--check' in sys.argv
    docs = recolectar()
    os.makedirs(DOCS, exist_ok=True)

    json_content = generar_json(docs)
    targets = {
        os.path.join(DOCS, 'indice-busqueda.json'): json_content,
        os.path.join(DOCS, 'indice-busqueda.js'): generar_js_bundle(docs, json_content),
        os.path.join(DOCS, 'indice-general.md'): generar_md_general(docs),
        os.path.join(DOCS, 'indice-por-area.md'): generar_md_areas(docs),
        os.path.join(DOCS, 'libros-paraguayos.md'): generar_md_libros(docs),
        os.path.join(DOCS, 'palabras-clave-universales.md'): generar_md_palabras_clave(docs),
    }
    changed = []
    for path, content in targets.items():
        if escribir_si_cambia(path, content, check):
            changed.append(os.path.relpath(path, ROOT))
    print(f'Documentos indexados: {len(docs)}')
    if changed:
        print(('A actualizar: ' if check else 'Actualizados: ') + ', '.join(changed))
    else:
        print('Índices ya actualizados (sin cambios).')
    if check and changed:
        sys.exit(1)


if __name__ == '__main__':
    main()
