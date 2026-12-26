# Guía de búsqueda y uso por IA

Esta guía explica cómo localizar documentos del acervo sin inventar datos. Todo lo
que necesita un agente o una persona está en `docs/indice-busqueda.json`; el
contenido íntegro de cada documento está en el `.md` que indica el campo `ruta`.

## 1. Archivos disponibles

| Archivo | Para qué sirve |
|---|---|
| `docs/indice-busqueda.json` | Índice máquina-legible: metadatos, encabezados, extracto y texto normalizado de búsqueda. **Fuente principal para IA.** |
| `docs/indice-busqueda.js` | El mismo índice como bundle JS (`window.INDICE_DATA`), usado por `public/search.html`. |
| `docs/indice-general.md` | Tabla maestra legible por humanos (215 filas). |
| `docs/indice-por-area.md` | Documentos agrupados por fuero y subcategoría. |
| `docs/libros-paraguayos.md` | Catálogo de los 9 "libros" (fueros) con descripción, conteo y textos fundamentales. |
| `docs/palabras-clave-universales.md` | Glosario de términos extraídos de los nombres de archivo y secciones "Palabras clave". |
| `docs/esquema-metadatos.md` | Esquema y vocabularios controlados del frontmatter. |
| `public/search.html` | Interfaz de búsqueda estática (sin backend). |

## 2. Estructura de `indice-busqueda.json`

```jsonc
{
  "meta": { "generado": "…", "total": 215, "campos": [...], "vocabulario_*": [...] },
  "por_fuero": { "CIVIL Y COMERCIAL": 42, ... },
  "por_tipo": { "LEY": 74, ... },
  "por_estado_vigencia": { "vigente": 178, ... },
  "documentos": [
    {
      "id": "civil-y-comercial__leyes-vigentes__ley-1334-1998-defensa-del-consumidor",
      "ruta": "CIVIL Y COMERCIAL/Leyes Vigentes/ley-1334-1998-defensa-del-consumidor.md",
      "titulo": "Ley N° 1334/1998 — De Defensa del Consumidor y del Usuario",
      "tipo": "LEY",
      "fuero": "CIVIL Y COMERCIAL",
      "subcategoria": "Leyes Vigentes",
      "numero_norma": "Ley N° 1334/1998",
      "fuente": "BACN — Biblioteca y Archivo del Congreso de la Nación",
      "url_fuente": "https://www.bacn.gov.py/leyes-paraguayas/897/…",
      "vigencia": "Vigente, con modificaciones (…)",
      "estado_vigencia": "vigente",
      "actualizado": "2026-11-27",
      "palabras_clave": ["defensa", "consumidor", "usuario"],
      "encabezados": ["Disposiciones generales", "…"],
      "extracto": "La **Ley N° 1334/1998** establece …",
      "busqueda": "texto normalizado (minúsculas, sin acentos) para coincidencias"
    }
  ]
}
```

- `busqueda` concatena título, número, fuero, subcategoría, tipo, estado,
  palabras clave, encabezados y extracto → úsalo para filtrar.
- Los campos `titulo`, `numero_norma`, `fuente`, `url_fuente`, `vigencia` y
  `actualizado` provienen del frontmatter de cada `.md` y no se modifican al
  indexar.

## 3. Búsqueda desde terminal

```bash
# Uso general (AND de tokens, sin distinción de acentos)
python3 scripts/buscar.py consumidor
python3 scripts/buscar.py "violencia domestica" --fuero "JUSTICIA DE PAZ"
python3 scripts/buscar.py --tipo CODIGO --estado vigente --limite 50
python3 scripts/buscar.py "plazos" --contenido   # además busca en el texto completo

# Salida JSON para encadenar con otras herramientas
python3 scripts/buscar.py --json "codigo penal" --limite 3
```

## 4. Búsqueda directa sobre el JSON

```bash
# Todos los códigos vigentes
jq -r '.documentos[] | select(.tipo=="CODIGO" and .estado_vigencia=="vigente") | .ruta' \
  docs/indice-busqueda.json

# Documentos de un fuero con una palabra en el campo busqueda
jq -r '.documentos[] | select(.fuero=="PENAL") | select(.busqueda | contains("ejecucion")) | "\(.titulo) — \(.ruta)"' \
  docs/indice-busqueda.json

# Jurisprudencia sobre violencia doméstica
jq -r '.documentos[] | select(.estado_vigencia=="jurisprudencia") | select(.busqueda | contains("violencia domestica")) | .ruta' \
  docs/indice-busqueda.json
```

En Python:

```python
import json, unicodedata

idx = json.load(open("docs/indice-busqueda.json", encoding="utf-8"))

def norm(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()

consulta = norm("prescripción")
hits = [d for d in idx["documentos"]
        if consulta in d["busqueda"] and d["fuero"] == "CIVIL Y COMERCIAL"]
for d in hits:
    print(d["titulo"], "→", d["ruta"])
```

## 5. Búsqueda en el navegador

Abra `public/search.html` (o `public/index.html`) directa o localmente:

```bash
python3 -m http.server 8000        # desde la raíz del repo
# http://localhost:8000/public/
```

Filtra en vivo por texto, fuero, tipo, estado y subcategoría; también acepta
parámetros `?q=…&fuero=…&tipo=…&estado=…`. Funciona sin servidor (vía `file://`)
porque carga `docs/indice-busqueda.js`.

Para GitHub Pages: publicar la rama `main` (carpeta raíz) desde *Settings → Pages*
deja el buscador en `https://FUDAPY.github.io/LESGILACION_PARAGUAYA_ZETTI/public/search.html`.

## 6. Protocolo para una IA (evitar alucinaciones)

1. **Seleccionar con el índice:** filtre `docs/indice-busqueda.json` por
   `fuero`, `tipo`, `estado_vigencia` y `busqueda`.
2. **Abrir el `.md` real:** lea el archivo de `ruta` antes de citar contenido
   normativo. El extracto del índice es solo una ayuda de desambiguación.
3. **Citar con fuente:** use `titulo`, `numero_norma` y `url_fuente` tal como
   aparecen en el frontmatter. No acorte ni reformule números de norma.
4. **No inferir vigencia:** el texto detallado está en `vigencia`; el campo
   `estado_vigencia` es una clasificación operativa (`vigente`, `derogada`,
   `jurisprudencia`, `informativa`, `no_determinada`). Si es `no_determinada`,
   informe que la vigencia no fue verificada.
5. **No inventar artículos:** si el artículo o dato no aparece en el `.md`,
   diga que no consta en el acervo.
6. **Jurisprudencia:** cuando `estado_vigencia` es `jurisprudencia`, el campo
   `vigencia` aclara que se trata de resoluciones de caso concreto; no las
   presente como precedente vinculante salvo que el propio documento lo diga.

## 7. Mantenimiento

```bash
python3 scripts/validar.py            # 0 errores esperado
python3 scripts/generar_indice.py --check   # 0 = índices al día
python3 scripts/normalizar_metadatos.py --check  # 0 = metadatos normalizados
```

Si edita un documento, actualice su `actualizado` y regenere los índices con
`python3 scripts/generar_indice.py`.
