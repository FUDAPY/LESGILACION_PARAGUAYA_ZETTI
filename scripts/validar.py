#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
validar.py — Valida el frontmatter y la coherencia del acervo legislativo.

Controles:
  - frontmatter YAML presente y parseable en todos los .md (salvo README.md)
  - campos obligatorios presentes y no vacíos
  - `tipo` en el vocabulario controlado
  - `fuero` en el vocabulario controlado y coincide con la carpeta de primer nivel
  - `estado_vigencia` en el vocabulario controlado y coherente con `vigencia`
  - `actualizado` con formato YYYY-MM-DD
  - `url_fuente` comienza con http (sin comillas escapadas)
  - `titulo` único (no duplicado)
  - el índice docs/indice-busqueda.json existe y cubre todos los archivos

Salida: exit 0 si no hay errores; exit 1 si hay errores.

Uso: python3 scripts/validar.py
"""
from __future__ import annotations

import datetime
import json
import os
import re
import sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, 'docs')
SKIP_DIRS = {'.git', 'docs', 'scripts', '.github', 'node_modules'}

TIPOS = {
    'LEY', 'CODIGO', 'CONSTITUCION NACIONAL', 'ACORDADA', 'JURISPRUDENCIA',
    'DOCTRINA', 'TRATADO INTERNACIONAL', 'RESOLUCION', 'OTRO',
}
FUEROS = {
    'CIVIL Y COMERCIAL', 'CONTENCIOSO ADMINISTRATIVO', 'JUSTICIA DE PAZ',
    'LABORAL', 'LEYES ESPECIALES Y TRANSVERSALES', 'NIÑEZ Y ADOLESCENCIA',
    'PENAL', 'SALA CONSTITUCIONAL', 'TRIBUNAL DE CUENTAS',
}
ESTADOS = {'vigente', 'derogada', 'jurisprudencia', 'informativa', 'no_determinada'}
REQUIRED = [
    'titulo', 'tipo', 'fuero', 'numero_norma', 'fuente', 'url_fuente',
    'vigencia', 'estado_vigencia', 'actualizado',
]

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from normalizar_metadatos import estado_vigencia  # noqa: E402


def main():
    errors = []
    warnings = []
    seen_titles = {}
    seen_nums = {}
    count = 0
    files_set = set()

    for root, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in sorted(files):
            if not f.endswith('.md') or f == 'README.md':
                continue
            p = os.path.join(root, f)
            rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
            # Solo forman parte del acervo los .md dentro de un fuero.
            if rel.split('/')[0] not in FUEROS:
                continue
            files_set.add(rel)
            count += 1
            text = open(p, encoding='utf-8').read()
            if not text.startswith('---\n'):
                errors.append(f'{rel}: sin frontmatter YAML')
                continue
            end = text.find('\n---', 3)
            if end == -1:
                errors.append(f'{rel}: frontmatter sin cierre ---')
                continue
            try:
                fm = yaml.safe_load(text[4:end])
            except Exception as exc:  # noqa: BLE001
                errors.append(f'{rel}: YAML inválido: {exc}')
                continue
            if not isinstance(fm, dict):
                errors.append(f'{rel}: frontmatter no es un mapa')
                continue

            for k in REQUIRED:
                v = fm.get(k)
                if v is None or (isinstance(v, str) and not v.strip()):
                    errors.append(f'{rel}: campo obligatorio vacío/faltante: {k}')

            tipo = fm.get('tipo')
            if tipo not in TIPOS:
                errors.append(f'{rel}: tipo fuera del vocabulario: {tipo!r}')
            fuero = fm.get('fuero')
            if fuero not in FUEROS:
                errors.append(f'{rel}: fuero fuera del vocabulario: {fuero!r}')
            if fuero != rel.split('/')[0]:
                errors.append(f'{rel}: fuero {fuero!r} no coincide con la carpeta {rel.split("/")[0]!r}')
            estado = fm.get('estado_vigencia')
            if estado not in ESTADOS:
                errors.append(f'{rel}: estado_vigencia fuera del vocabulario: {estado!r}')
            else:
                want = estado_vigencia(str(fm.get('vigencia', '')))
                if estado != want:
                    errors.append(f'{rel}: estado_vigencia={estado!r} no coincide con la regla ({want!r})')

            act = str(fm.get('actualizado', ''))
            if not re.match(r'^\d{4}-\d{2}-\d{2}$', act):
                errors.append(f'{rel}: actualizado inválido (YYYY-MM-DD): {act!r}')
            else:
                try:
                    datetime.date.fromisoformat(act)
                except ValueError:
                    errors.append(f'{rel}: actualizado no es fecha real: {act!r}')

            url = str(fm.get('url_fuente', ''))
            if '\\"' in url or not url.startswith('http'):
                errors.append(f'{rel}: url_fuente inválida: {url!r}')

            titulo = str(fm.get('titulo', '')).strip()
            if titulo in seen_titles:
                errors.append(f'{rel}: titulo duplicado con {seen_titles[titulo]}')
            else:
                seen_titles[titulo] = rel

            num_key = (fuero, str(fm.get('numero_norma', '')).strip())
            seen_nums.setdefault(num_key, []).append(rel)

    # Duplicados de (fuero, numero_norma): advertencia (varios tomos por norma)
    for (fuero, num), rels in seen_nums.items():
        if len(rels) > 1:
            warnings.append(f'{fuero} / {num!r}: {len(rels)} documentos ({", ".join(rels)})')

    # Corpus troceado (chunks)
    chunks_path = os.path.join(DOCS, 'corpus-chunks.jsonl')
    chunks_count = 0
    if not os.path.exists(chunks_path):
        errors.append('Falta docs/corpus-chunks.jsonl (ejecutar scripts/generar_chunks.py)')
    else:
        try:
            ids = set()
            por_ruta = {}
            for linea in open(chunks_path, encoding='utf-8'):
                linea = linea.strip()
                if not linea:
                    continue
                c = json.loads(linea)
                chunks_count += 1
                cid = c.get('chunk_id')
                if not cid or cid in ids:
                    errors.append(f'Chunk con chunk_id vacío o duplicado: {cid!r}')
                ids.add(cid)
                ruta = c.get('ruta')
                if ruta not in files_set:
                    errors.append(f'Chunk {cid}: ruta inexistente {ruta!r}')
                if not str(c.get('texto', '')).strip():
                    errors.append(f'Chunk {cid}: texto vacío')
                if c.get('fuero') != (ruta or '').split('/')[0]:
                    errors.append(f'Chunk {cid}: fuero no coincide con la ruta')
                por_ruta[ruta] = por_ruta.get(ruta, 0) + 1
            sin_chunks = files_set - set(por_ruta)
            if sin_chunks:
                errors.append(f'Documentos sin chunks ({len(sin_chunks)}): {sorted(sin_chunks)[:5]}')
        except Exception as exc:  # noqa: BLE001
            errors.append(f'corpus-chunks.jsonl inválido: {exc}')

    # Índice de búsqueda
    idx_path = os.path.join(DOCS, 'indice-busqueda.json')
    if not os.path.exists(idx_path):
        errors.append('Falta docs/indice-busqueda.json (ejecutar scripts/generar_indice.py)')
    else:
        try:
            idx = json.load(open(idx_path, encoding='utf-8'))
            if idx.get('meta', {}).get('total') != count:
                errors.append(f'Índice desactualizado: total={idx.get("meta", {}).get("total")} vs archivos={count}')
            rutas = {d['ruta'] for d in idx.get('documentos', [])}
            faltan = files_set - rutas
            sobran = rutas - files_set
            if faltan:
                errors.append(f'Índice sin {len(faltan)} archivo(s): {sorted(faltan)[:5]}')
            if sobran:
                errors.append(f'Índice con {len(sobran)} ruta(s) inexistente(s): {sorted(sobran)[:5]}')
        except Exception as exc:  # noqa: BLE001
            errors.append(f'Índice JSON inválido: {exc}')

    print(f'Documentos validados: {count}')
    print(f'Chunks validados: {chunks_count}')
    print(f'Advertencias: {len(warnings)}')
    for w in warnings:
        print('  [aviso]', w)
    print(f'Errores: {len(errors)}')
    for e in errors:
        print('  [error]', e)
    sys.exit(1 if errors else 0)


if __name__ == '__main__':
    main()
