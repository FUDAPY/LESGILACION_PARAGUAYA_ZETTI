#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
normalizar_metadatos.py — Normaliza el frontmatter YAML del acervo legislativo.

Reglas (deterministas, sin inventar datos):
  1. `tipo` se lleva al vocabulario controlado del README:
     LEY | CODIGO | CONSTITUCION NACIONAL | ACORDADA | JURISPRUDENCIA | DOCTRINA |
     TRATADO INTERNACIONAL | RESOLUCION | OTRO
  2. `url_fuente`: se corrigen valores con comillas escapadas (\\"https://...\\")
     que dejaban la URL inutilizable.
  3. Se agrega `estado_vigencia` (vocabulario controlado) derivado del texto
     existente de `vigencia`, sin alterar el campo `vigencia` original.

Uso:  python3 scripts/normalizar_metadatos.py [--check]
      --check  no escribe; solo informa qué archivos cambiarían.
"""
from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {'.git', 'docs', 'scripts', '.github', 'node_modules', 'public'}
FUEROS = {
    'CIVIL Y COMERCIAL', 'CONTENCIOSO ADMINISTRATIVO', 'JUSTICIA DE PAZ',
    'LABORAL', 'LEYES ESPECIALES Y TRANSVERSALES', 'NIÑEZ Y ADOLESCENCIA',
    'PENAL', 'SALA CONSTITUCIONAL', 'TRIBUNAL DE CUENTAS',
}

# Mapping de valores no canónicos -> vocabulario controlado (README §3)
TIPO_MAP = {
    'Código de fondo': 'CODIGO',
    'Código orgánico': 'CODIGO',
    'Código procesal': 'CODIGO',
    'Código de forma': 'CODIGO',
    'Ley orgánica del Poder Judicial': 'CODIGO',
    'Doctrina judicial sistematizada': 'DOCTRINA',
    'Acordada de la Corte Suprema de Justicia': 'ACORDADA',
    'Ficha de jurisprudencia': 'JURISPRUDENCIA',
    'Tratado internacional aprobado por ley': 'TRATADO INTERNACIONAL',
    'Índice de jurisprudencia': 'OTRO',
    'Índice analítico de acordadas': 'OTRO',
    'Perfil institucional y análisis de datos publicados': 'OTRO',
    'Cuadro sinóptico de consulta': 'OTRO',
    'Guía de fuentes': 'OTRO',
    'Guía metodológica de consulta': 'OTRO',
    'CUADRO': 'OTRO',
}

TIPOS_CANONICOS = {
    'LEY', 'CODIGO', 'CONSTITUCION NACIONAL', 'ACORDADA', 'JURISPRUDENCIA',
    'DOCTRINA', 'TRATADO INTERNACIONAL', 'RESOLUCION', 'OTRO',
}


def estado_vigencia(vigencia: str) -> str:
    """Deriva el estado normalizado (vocabulario controlado) desde `vigencia`.

    Reglas en orden (la primera coincidencia gana):
      vigente        -> el texto empieza con "Vigente"
      derogada       -> el texto empieza con "Derogada"
      informativa    -> contiene índice / perfil / guía / síntesis /
                        "criterios correspondientes"
      jurisprudencia -> contiene resolución judicial / fallo(s) / publicado; /
                        criterio / doctrina constitucional
      no_determinada -> "no localizado", "pendiente de cotejo" o "No determinada"
      vigente        -> "Aplicable conforme..."
    """
    low = vigencia.strip().lower()
    if low.startswith('vigente'):
        return 'vigente'
    if low.startswith('derogada'):
        return 'derogada'
    if any(k in low for k in ('índice', 'perfil', 'guía', 'síntesis')):
        return 'informativa'
    if 'criterios correspondientes' in low:
        return 'informativa'
    if any(k in low for k in (
        'resolución judicial', 'fallo', 'fallos', 'publicado;',
        'criterio', 'doctrina constitucional',
    )):
        return 'jurisprudencia'
    if 'no localizado' in low or 'pendiente de cotejo' in low or low == 'no determinada':
        return 'no_determinada'
    if 'aplicable conforme' in low:
        return 'vigente'
    return 'no_determinada'


def split_frontmatter(text: str):
    """Devuelve (lineas_fm, resto). lineas_fm incluye las líneas entre --- y ---."""
    if not text.startswith('---\n'):
        return None, text
    end = text.find('\n---', 3)
    if end == -1:
        return None, text
    fm_block = text[4:end]      # líneas entre los delimitadores
    rest = text[end + 4:]       # desde el carácter siguiente a "---"
    return fm_block.split('\n'), rest


def parse_line(line: str):
    """Devuelve (clave, valor_crudo) o None."""
    if ':' not in line:
        return None
    key, raw = line.split(':', 1)
    key = key.strip()
    if not key or not key.replace('_', '').isalnum():
        return None
    return key, raw.strip()


def unquote(raw: str) -> str:
    v = raw.strip()
    if len(v) >= 2 and v[0] == '"' and v[-1] == '"':
        return v[1:-1]
    return v


def quote(v: str) -> str:
    return '"' + v.replace('"', '\\"') + '"'


def process(path: str, check: bool = False):
    with open(path, 'r', encoding='utf-8') as fh:
        text = fh.read()
    lines, rest = split_frontmatter(text)
    if lines is None:
        return ['sin frontmatter'], False

    changed = []
    out_lines = []
    parsed = []
    for line in lines:
        p = parse_line(line)
        parsed.append((p, line))

    # ¿ya existe estado_vigencia?
    existing_estado = next((unquote(p[1]) for p, _ in parsed if p and p[0] == 'estado_vigencia'), None)
    vigencia_val = next((unquote(p[1]) for p, _ in parsed if p and p[0] == 'vigencia'), '')

    for p, line in parsed:
        if not p:
            out_lines.append(line)
            continue
        key, raw = p
        val = unquote(raw)

        if key == 'tipo':
            new = TIPO_MAP.get(val, val)
            if new not in TIPOS_CANONICOS:
                new = TIPO_MAP.get(val, val)
            if new != val:
                changed.append(f'tipo: {val!r} -> {new!r}')
                out_lines.append(f'tipo: {quote(new)}')
            else:
                out_lines.append(line)
            continue

        if key == 'url_fuente' and '\\"' in val:
            new = val.replace('\\"', '')
            changed.append('url_fuente: comillas escapadas corregidas')
            out_lines.append(f'url_fuente: {quote(new)}')
            continue

        if key == 'estado_vigencia':
            # se regenera siempre; se inserta en su lugar
            want = estado_vigencia(vigencia_val)
            if val != want:
                changed.append(f'estado_vigencia: {val!r} -> {want!r}')
            out_lines.append(f'estado_vigencia: {quote(want)}')
            continue

        out_lines.append(line)
        if key == 'vigencia':
            # si no existe estado_vigencia, lo insertamos justo después de vigencia
            if existing_estado is None:
                want = estado_vigencia(val)
                out_lines.append(f'estado_vigencia: {quote(want)}')
                changed.append(f'estado_vigencia agregado: {want!r}')

    if not changed:
        return [], False

    # Reconstrucción: mismas líneas + delimitador + resto tal cual estaba.
    new_text = '---\n' + '\n'.join(out_lines) + '\n---' + rest
    if not rest.endswith('\n'):
        new_text += '\n'
    if not check:
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write(new_text)
    return changed, True


def main():
    check = '--check' in sys.argv
    total = 0
    modified = 0
    details = []
    for root, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in sorted(files):
            if not f.endswith('.md') or f == 'README.md':
                continue
            p = os.path.join(root, f)
            rel = os.path.relpath(p, ROOT)
            # Solo los documentos dentro de un fuero (no README/CHANGELOG raíz).
            if rel.replace(os.sep, '/').split('/')[0] not in FUEROS:
                continue
            total += 1
            changes, did = process(p, check=check)
            if did:
                modified += 1
                details.append((rel, changes))
    print(f'Archivos analizados: {total}')
    print(f'Archivos {"a modificar" if check else "modificados"}: {modified}')
    for rel, changes in details[:20]:
        print(f'  - {rel}: {"; ".join(changes)}')
    if len(details) > 20:
        print(f'  ... y {len(details) - 20} más')
    if check and modified:
        sys.exit(1)


if __name__ == '__main__':
    main()
