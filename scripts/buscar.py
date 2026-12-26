#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
buscar.py — Búsqueda rápida sobre el acervo legislativo.

Lee docs/indice-busqueda.json (generado por scripts/generar_indice.py) y
filtra por palabras clave y/o metadatos. Pensado tanto para uso humano como
para ser invocado por una IA.

Ejemplos:
  python3 scripts/buscar.py consumidor
  python3 scripts/buscar.py "violencia domestica" --fuero "JUSTICIA DE PAZ"
  python3 scripts/buscar.py --tipo LEY --estado vigente --limite 50
  python3 scripts/buscar.py "telefono" --contenido
  python3 scripts/buscar.py --json "codigo penal"

Opciones:
  --fuero, --tipo, --estado, --subcategoria   filtros exactos
  --limite N        máximo de resultados (default 20)
  --contenido       además del índice, busca en el texto de los .md
  --json            salida JSON
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, 'docs', 'indice-busqueda.json')

SKIP_DIRS = {'.git', 'docs', 'scripts', '.github', 'node_modules'}


def norm(s: str) -> str:
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    return ' '.join(s.lower().split())


def load_index():
    if not os.path.exists(INDEX):
        print('No existe docs/indice-busqueda.json. Ejecutar: python3 scripts/generar_indice.py',
              file=sys.stderr)
        sys.exit(2)
    return json.load(open(INDEX, encoding='utf-8'))


def search_fulltext(files, tokens):
    """Busca tokens en el contenido completo de los .md (opcional)."""
    hits = set()
    for rel in files:
        p = os.path.join(ROOT, rel)
        try:
            text = norm(open(p, encoding='utf-8', errors='ignore').read())
        except OSError:
            continue
        if all(t in text for t in tokens):
            hits.add(rel)
    return hits


def main():
    ap = argparse.ArgumentParser(description='Búsqueda sobre el acervo legislativo.')
    ap.add_argument('consulta', nargs='*', help='palabras a buscar (AND)')
    ap.add_argument('--fuero')
    ap.add_argument('--tipo')
    ap.add_argument('--estado')
    ap.add_argument('--subcategoria')
    ap.add_argument('--limite', type=int, default=20)
    ap.add_argument('--contenido', action='store_true')
    ap.add_argument('--json', action='store_true')
    args = ap.parse_args()

    data = load_index()
    tokens = [norm(t) for t in args.consulta if t.strip()]
    docs = data.get('documentos', [])

    def match(d):
        if args.fuero and d['fuero'] != args.fuero:
            return False
        if args.tipo and d['tipo'] != args.tipo:
            return False
        if args.estado and d['estado_vigencia'] != args.estado:
            return False
        if args.subcategoria and d['subcategoria'] != args.subcategoria:
            return False
        if tokens:
            hay = d.get('busqueda', '')
            if not all(t in hay for t in tokens):
                return False
        return True

    results = [d for d in docs if match(d)]

    if tokens and args.contenido:
        # añade coincidencias en el texto completo que no estén en el índice
        candidatos = [d for d in docs if d not in results and
                      (not args.fuero or d['fuero'] == args.fuero) and
                      (not args.tipo or d['tipo'] == args.tipo) and
                      (not args.estado or d['estado_vigencia'] == args.estado) and
                      (not args.subcategoria or d['subcategoria'] == args.subcategoria)]
        hits = search_fulltext([d['ruta'] for d in candidatos], tokens)
        for d in candidatos:
            if d['ruta'] in hits:
                results.append(d)

    results = results[:args.limite]

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=1))
        return

    print(f'Resultados: {len(results)} (de {len(docs)} documentos)')
    for i, d in enumerate(results, 1):
        print(f'\n[{i}] {d["titulo"]}')
        print(f'    tipo={d["tipo"]}  fuero={d["fuero"]}  estado={d["estado_vigencia"]}')
        print(f'    norma={d["numero_norma"]}')
        print(f'    ruta={d["ruta"]}')
        if d.get('extracto'):
            print(f'    extracto={d["extracto"][:180]}')


if __name__ == '__main__':
    main()
