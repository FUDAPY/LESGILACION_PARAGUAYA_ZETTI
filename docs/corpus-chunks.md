# Corpus troceado por artículo y sección (`corpus-chunks.jsonl`)

> Generado por `scripts/generar_chunks.py`. Inspirado en el *Title Chunker* de
> RAGFlow: cada fragmento conserva la ruta de encabezados donde aparece y los
> metadatos del documento, para que una IA recupere la unidad jurídica exacta
> (artículo, sección o preámbulo) en lugar de un documento entero.

## Archivos

| Archivo | Contenido |
|---|---|
| [`docs/corpus-chunks.jsonl`](corpus-chunks.jsonl) | Un chunk JSON por línea; 14 428 fragmentos de los 215 documentos. |
| [`docs/chunks-estadisticas.md`](chunks-estadisticas.md) | Conteos y tamaños: chunks por tipo, fuero, tipo de documento, documentos con más chunks y documentos sin artículos. |
| `scripts/generar_chunks.py` | Generador idempotente; `--check` falla si los archivos no están al día. |

## Reglas de troceado

1. **Documentos con articulado** (122 de 215): cada artículo es un chunk
   (`tipo_chunk = "articulo"`). Se reconocen los formatos reales del acervo:
   `**Art. 5.-**`, `**Art. 5°.-**`, `**Art. 5 (título).-**`,
   `Artículo 5°.-`, `Artículo 5.`, `Art. 1.050.` y `**Artículo I**`.
   - Los marcadores en texto plano solo se aceptan cuando representan al menos
     el 10 % de los marcadores del documento (así el Código Rural conserva sus
     artículos en texto plano, pero no se parte una ley que cita el texto
     reformado de otro artículo).
2. **Preámbulo y secciones**: lo anterior al primer artículo se marca como
   `preambulo`; lo posterior que no es artículo (notas, anexos, etc.) como
   `seccion`. Se separan por encabezados Markdown H2–H6 y por etiquetas
   `LIBRO`, `TÍTULO`, `CAPÍTULO`, `SECCIÓN` (romanas, arábigas o escritas).
   El título inmediatamente inferior a una etiqueta desnuda (`TITULO I` →
   `DISPOSICIONES GENERALES`) se incorpora a la jerarquía.
3. **Documentos sin articulado** (93 de 215: jurisprudencia, doctrina,
   índices, acordadas, guías): se trocean por encabezados Markdown.
4. **Límite de tamaño**: si un fragmento supera 6000 caracteres se divide por
   párrafos o líneas con solapamiento de 300 caracteres; se indica con
   `parte` y `partes`.
5. **Fidelidad**: el campo `texto` es una porción literal del cuerpo del
   documento (se eliminan solo líneas horizontales `---`/`***` y espacios
   sobrantes). Las líneas de encabezado viven en `jerarquia`, no se duplican
   dentro de `texto`. No se agrega ni resume contenido.

## Esquema de cada chunk

| Campo | Tipo | Descripción |
|---|---|---|
| `chunk_id` | string | Identificador estable: `<doc_id>--c<NNNN>` (orden global dentro del documento). |
| `doc_id` | string | Id del documento, igual que en `indice-busqueda.json`. |
| `orden` | int | Posición del chunk dentro del documento (1…n). |
| `ruta` | string | Ruta relativa del Markdown original. |
| `titulo` | string | `titulo` del frontmatter del documento. |
| `tipo` | string | `tipo` normalizado (`LEY`, `CODIGO`, `JURISPRUDENCIA`, …). |
| `fuero` | string | Fuero/área (carpeta de primer nivel). |
| `subcategoria` | string | Carpeta de segundo nivel. |
| `numero_norma` | string | `numero_norma` del frontmatter. |
| `estado_vigencia` | string | `vigente`, `derogada`, `jurisprudencia`, `informativa` o `no_determinada`. |
| `tipo_chunk` | string | `articulo`, `seccion` o `preambulo`. |
| `articulo` | string \| null | Número/etiqueta del artículo (`"5"`, `"1.050"`, `"I"`, `"5 bis"`); `null` si no es artículo. |
| `jerarquia` | list[string] | Ruta de encabezados vigente al inicio del fragmento (H1 → H6 y etiquetas de sección). |
| `texto` | string | Texto literal del fragmento (Markdown original). |
| `caracteres` | int | Largo de `texto`. |
| `palabras` | int | Cantidad de palabras de `texto` (separadas por espacios). |
| `parte` / `partes` | int | Si el fragmento se dividió, número de parte y total. |
| `palabras_clave` | list[string] | Palabras clave deterministas del documento (las mismas de `indice-busqueda.json`). |

### Ejemplo (fragmento real de `Código Civil`, Libro 1)

```json
{
  "chunk_id": "civil-y-comercial__codigos__codigo-civil-libro-1-personas-y-familia--c0004",
  "doc_id": "civil-y-comercial__codigos__codigo-civil-libro-1-personas-y-familia",
  "orden": 4,
  "ruta": "CIVIL Y COMERCIAL/Codigos/codigo-civil-libro-1-personas-y-familia.md",
  "titulo": "Código Civil (Ley N° 1183/1985) — Título Preliminar y Libro Primero: Personas y Familia (texto íntegro)",
  "tipo": "CODIGO",
  "fuero": "CIVIL Y COMERCIAL",
  "subcategoria": "Codigos",
  "numero_norma": "Ley N° 1183/1985",
  "estado_vigencia": "vigente",
  "tipo_chunk": "articulo",
  "articulo": "2.",
  "jerarquia": [
    "Código Civil (Ley N° 1183/1985) — Título Preliminar y Libro Primero: Personas y Familia (texto íntegro)",
    "Texto Íntegro",
    "TITULO PRELIMINAR — DE LAS DISPOSICIONES GENERALES"
  ],
  "texto": "**Art. 2.-** - Las leyes disponen para el futuro, no tienen efecto retroactivo, ni pueden alterar los derechos adquiridos. Las leyes nuevas deben ser aplicadas a los hechos anteriores solamente cuando priven a las personas de meros derechos en expectativa, o de facultades que les eran propias y no hubiesen ejercido.\n\nLas nuevas leyes no pueden invalidar o alterar los hechos cumplidos ni los efectos producidos bajo el imperio de las antiguas leyes.",
  "caracteres": 451,
  "palabras": 73,
  "parte": 1,
  "partes": 1,
  "palabras_clave": ["personas", "familia"]
}
```

(El `articulo` conserva la puntuación tal como se detectó en el marcador,
p. ej. `"2."`.)

## Uso para IA / RAG

```python
import json

chunks = [json.loads(l) for l in open('docs/corpus-chunks.jsonl', encoding='utf-8')]
# Buscar un artículo concreto:
art = next(c for c in chunks
           if 'codigo-civil-libro-1' in c['ruta'] and c['articulo'] == '2.')
print(' > '.join(art['jerarquia']))
print(art['texto'])
```

- Para citar una respuesta, devolver `ruta`, `articulo`, `jerarquia` y
  `chunk_id`; el texto de la cita debe provenir de `texto`.
- Para filtrar por vigencia o fuero, usar `estado_vigencia` y `fuero` (los
  mismos vocabularios controlados del resto del acervo).
- `chunk_id` es estable mientras no cambie el orden de los fragmentos del
  documento: sirve como referencia reproducible en evaluaciones.

## Verificación

```bash
python3 scripts/generar_chunks.py --check   # exit 0 si los chunks están al día
python3 scripts/validar.py                  # valida cobertura, ids únicos y texto no vacío
```

Resultado actual: **215 documentos cubiertos, 14 428 chunks** (13 215 de
artículo, 962 de sección, 251 de preámbulo), **0 errores**.
