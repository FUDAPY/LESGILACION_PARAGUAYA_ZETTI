# Bitácora de implementación — resumen por fase

Implementación del plan JR STORE sobre el acervo `LESGILACION_PARAGUAYA_ZETTI`
(documento base: [`README.md`](../README.md)). Fecha: 2026-12-26. Rama de
trabajo: `main`.

## Fase 0 — Auditoría del acervo real

- 215 documentos `.md` (más `README.md`) en 9 fueros.
- **Hallazgo que corrige el diagnóstico inicial del plan:** los 215 documentos
  **ya tenían** frontmatter YAML completo con el orden fijo `titulo`, `tipo`,
  `fuero`, `numero_norma`, `fuente`, `url_fuente`, `vigencia`, `actualizado`.
  No se creó frontmatter desde cero ni se tocó el cuerpo de los documentos.
- Problemas reales detectados:
  - `tipo` con 30 valores no canónicos (p. ej. `Código de fondo`,
    `Ficha de jurisprudencia`, `CUADRO`, `Guía de fuentes`).
  - 22 valores de `url_fuente` con comillas escapadas (`\"https://…\"`) que
    inutilizaban el enlace.
  - `vigencia` con 60 textos libres, sin un campo operativo de estado.
  - Ausencia de índices, búsqueda, validación y CI.
- No se inventaron campos del plan que el acervo no tenía (`area`,
  `fecha_promulgacion`, `numero_gaceta`, `palabras_clave` como campo de
  frontmatter): se respetó el esquema real del README y `fuero` cumple el rol
  de área. Las palabras clave se derivan al indexar desde el nombre de archivo
  y las secciones «Palabras clave» existentes.

## Fase 1 — Normalización de metadatos

Script: `scripts/normalizar_metadatos.py` (idempotente, con `--check`).

- `tipo` normalizado a los 9 valores canónicos del README en **30 documentos**:
  - `Código de fondo/orgánico/procesal/de forma` y `Ley orgánica del Poder
    Judicial` → `CODIGO`.
  - `Ficha de jurisprudencia` → `JURISPRUDENCIA`.
  - `Tratado internacional aprobado por ley` → `TRATADO INTERNACIONAL`.
  - `Acordada de la Corte Suprema de Justicia` → `ACORDADA`.
  - `Doctrina judicial sistematizada` → `DOCTRINA`.
  - `Índice de jurisprudencia`, `Índice analítico de acordadas`, `Perfil
    institucional y análisis de datos publicados`, `Cuadro sinóptico de
    consulta`, `CUADRO`, `Guía de fuentes`, `Guía metodológica de consulta`
    → `OTRO`.
- `url_fuente`: **22** enlaces corregidos (comillas escapadas eliminadas).
- `estado_vigencia` agregado a los **215** documentos a partir de una regla
  determinista sobre el texto de `vigencia` (que no se modificó):
  `vigente` 178 · `jurisprudencia` 24 · `informativa` 9 · `no_determinada` 3 ·
  `derogada` 1.
- Distribución final de `tipo`: LEY 74 · JURISPRUDENCIA 47 · CODIGO 28 ·
  TRATADO INTERNACIONAL 22 · OTRO 17 · ACORDADA 14 · DOCTRINA 11 ·
  CONSTITUCION NACIONAL 1 · RESOLUCION 1. Total 215.

## Fase 2 — Índices y catálogo de libros

Script: `scripts/generar_indice.py` (regenera todo, `--check` falla si hay
diferencias).

Generados:

- `docs/indice-busqueda.json` — índice para IA con metadatos, subcategoría,
  palabras clave derivadas, encabezados H2/H3, extracto y campo `busqueda`
  (minúsculas, sin acentos). Incluye resúmenes `por_fuero`, `por_tipo` y
  `por_estado_vigencia`.
- `docs/indice-busqueda.js` — bundle `window.INDICE_DATA` para el buscador
  estático (funciona incluso con `file://`).
- `docs/indice-general.md` — 215 filas con enlace relativo a cada documento.
- `docs/indice-por-area.md` — agrupado por fuero y subcategoría.
- `docs/libros-paraguayos.md` — catálogo de los 9 «libros» (fueros) con
  descripción, conteo, códigos y textos fundamentales y detalle de
  subcategorías.
- `docs/palabras-clave-universales.md` — 461 términos con su frecuencia.

## Fase 3 — Validación y limpieza

Script: `scripts/validar.py` (exit 1 con errores).

Controles: frontmatter presente y parseable · 9 campos obligatorios no vacíos ·
`tipo`, `fuero` y `estado_vigencia` dentro del vocabulario · `fuero` coincide
con la carpeta de primer nivel · `estado_vigencia` coherente con la regla sobre
`vigencia` · `actualizado` es fecha real `YYYY-MM-DD` · `url_fuente` es URL
http(s) sin comillas escapadas · `titulo` sin duplicados · cobertura exacta y
`total` del índice JSON.

Resultado: **215 documentos, 0 errores, 5 advertencias** (todas informativas:
varias entregas con el mismo `numero_norma`, p. ej. los 5 libros del Código
Civil más su guía, que comparten `Ley N° 1183/1985`).

## Fase 4 — Búsqueda

- `scripts/buscar.py`: CLI con filtros `--fuero`, `--tipo`, `--estado`,
  `--subcategoria`, `--limite`, `--contenido` (búsqueda en texto completo) y
  `--json`.
- `public/search.html` (+ `public/index.html` que redirige): buscador estático
  sin backend que lee `docs/indice-busqueda.js`; filtra por texto con
  puntuación, fuero, tipo, estado y subcategoría, con atajos «Solo normas
  vigentes», «Solo jurisprudencia», «Solo códigos» y parámetros de URL.
- `docs/busqueda-simple.md`: estructura del JSON, ejemplos con `jq`/Python y
  protocolo anti-alucinación para IA.
- Se optó por índice JSON + búsqueda nativa en JS (sin Lunr.js/Typesense) para
  no añadir dependencias ni backend; el campo `busqueda` y los vocabularios son
  compatibles con cualquiera de esos motores si más adelante se requiere.

## Fase 5 — Versionado, CI y despliegue

- `.github/workflows/validar.yml`: en push/PR a `main` instala PyYAML y ejecuta
  `normalizar_metadatos.py --check`, `generar_indice.py --check` y
  `validar.py`. El primer run falló porque `CHANGELOG.md` (raíz) se colaba como
  documento del acervo; se limitó la recolección y validación a los `.md`
  ubicados dentro de los 9 fueros. Runs posteriores: **success**.
- `requirements-dev.txt` (`pyyaml>=6.0`), `.gitattributes` (LF) y
  `.gitignore` (se añade `__pycache__/`).
- README actualizado: esquema con `estado_vigencia` y sección 5 «Índices,
  Búsqueda y Validación».
- Tag `v1.0.0` («Primera versión estructurada con metadatos normalizados,
  índices, búsqueda y validación») publicado en `origin`.
- GitHub Pages habilitado (fuente: rama `main`, raíz) y publicado:
  <https://fudapy.github.io/LESGILACION_PARAGUAYA_ZETTI/public/search.html>.
  Se añadió `.nojekyll` porque el build Jekyll devolvía 404 para las carpetas
  con espacios (`CIVIL Y COMERCIAL/…`); con `.nojekyll` los `.md` y el
  buscador se sirven correctamente (verificado con HTTP 200 y búsqueda real).
- **Pendiente (opcional):** replicar la normalización en las 8 ramas
  `feat/acervo-*` si se desea converger todas; esta iteración trabajó solo
  sobre `main`. → **Resuelto en la Fase 6.**

## Fase 6 — Convergencia de las ramas `feat/acervo-*`

- Las 8 ramas `feat/acervo-*` eran ancestros de `main` (es decir, ya estaban
  completamente contenidas en `main`), salvo
  `feat/acervo-contencioso-administrativo`, que tenía un commit local sin
  publicar (`a7ad3b2`, «incorporar 5 fichas de jurisprudencia CSJ del fuero
  Contencioso Administrativo»). Ese commit añadía 5 fichas bajo la carpeta
  `CONTENCIOSIOSO ADMINISTRATIVO` (sin la segunda «O»). Se verificó que las 5
  fichas **ya están en `main`** en `CONTENCIOSO ADMINISTRATIVO/Jurisprudencia
  CSJ/` con el cuerpo idéntico (comparado por md5 tras el frontmatter) y los
  metadatos normalizados; el commit quedó respaldado localmente con el tag
  `respaldo-contencioso-a7ad3b2`.
- Se reparó el worktree de `feat/acervo-penal` (su archivo `.git` apuntaba a la
  ruta antigua del repo, anterior a moverlo a `Escritorio/varios/`) mediante
  `git worktree repair`; estaba limpio.
- Todas las ramas `feat/acervo-*` locales se fast-forwardearon a `main` y se
  publicaron en `origin` (sin `--force`: todos los pushes fueron
  fast-forward). Resultado: **`main` y las 8 ramas `feat/acervo-*` apuntan al
  mismo commit**, con los mismos metadatos normalizados, índices, búsqueda,
  validación y CI. No se perdió contenido.

## Fase 7 — Troceado jurídico por artículo/sección (inspirado en RAGFlow)

- Referencia estudiada: repositorio `infiniflow/ragflow` (documentación de
  *Title Chunker* —modo Hierarchy—, *Laws*, metadatos, compilación de
  conocimiento y *Retrieval Testing*).
- `scripts/generar_chunks.py` trocea los 215 documentos en **14 428 chunks**
  (13 215 de artículo, 962 de sección, 251 de preámbulo) y genera:
  - `docs/corpus-chunks.jsonl` (un JSON por línea, autocontenido: texto
    literal + metadatos + `jerarquia` + `tipo_chunk` + `articulo`).
  - `docs/chunks-estadisticas.md`.
  - `docs/corpus-chunks.md` (esquema, reglas y ejemplo real).
- Reglas verificadas contra el corpus real: formatos de artículo en negrita,
  texto plano, romanos y con paréntesis descriptivo; marcadores planos solo
  si son >= 10 % del documento (evita partir la Ley 5895 al citar el
  «Art. 1.050.»); jerarquía por encabezados Markdown y etiquetas
  LIBRO/TÍTULO/CAPÍTULO/SECCIÓN; subtítulos bajo etiquetas desnudas;
  fragmentos > 6000 caracteres divididos con solapamiento de 300; documentos
  sin articulado (93) troceados por encabezados.
- Resultado de cobertura: 0 documentos sin chunks, 0 `chunk_id` duplicados,
  0 textos vacíos; 215/215 documentos. `validar.py` valida la cobertura y
  coherencia de `corpus-chunks.jsonl`; el workflow añade
  `generar_chunks.py --check`.
- `README.md` actualizado (tabla de recursos y comandos).

## Fase 8 — Grafo de referencias normativas (inspirado en el Knowledge Graph de RAGFlow)

- `scripts/generar_grafo.py` extrae **solo citas literales** del cuerpo de los
  documentos: `Ley N° X/AAAA`, `Acordada Nº`, `Resolución ... Nº`,
  `Decreto N°`, `Decreto-Ley N°`, `Acuerdo y Sentencia`/`AyS`,
  `Auto Interlocutorio Nº` y la mención literal «Constitución Nacional».
  No infiere relaciones implícitas, temas ni vínculos por artículo aislado.
- Catálogo de normas construido desde `numero_norma` del frontmatter (156
  claves; una norma puede estar en varios documentos, p. ej. los 6 tomos del
  Código Civil). Cada cita se resuelve contra ese catálogo; si no hay
  documento en el acervo queda como `resuelta: false` (no se inventan
  destinos). Los años de dos dígitos se resuelven contra el catálogo o con
  pivote 30; las citas sin año solo si el número es único en el catálogo.
- Se excluyen las auto-referencias (un documento que menciona la norma que él
  mismo contiene) y falsos positivos como «cumplir la Ley 1. Cada Estado» o
  «ley 1» en minúscula sin número de norma.
- Resultado: **215 documentos; 391 normas citadas (93 presentes en el acervo,
  298 externas/no resueltas); 1 171 menciones**; cada arista guarda hasta 2
  contextos literales para auditoría. 46 documentos no tienen citas salientes.
- Salidas: `docs/grafo-referencias.json` (1,4 MB; `meta`, `normas` y
  `documentos`, aristas simétricas documento↔norma) y
  `docs/grafo-referencias.md` (resumen legible).
- `validar.py` comprueba cobertura, simetría de aristas, destinos existentes,
  contextos no vacíos y totales; el workflow añade `generar_grafo.py --check`.
- `README.md`, este documento y `CHANGELOG.md` actualizados.

## Comandos de verificación

```bash
python3 scripts/normalizar_metadatos.py --check   # exit 0
python3 scripts/generar_indice.py --check         # exit 0
python3 scripts/generar_chunks.py --check         # exit 0
python3 scripts/generar_grafo.py --check          # exit 0
python3 scripts/validar.py                        # 0 errores, 14 428 chunks, 391 normas
python3 scripts/buscar.py "violencia domestica" --fuero "JUSTICIA DE PAZ"
python3 -m http.server 8000   # abrir http://localhost:8000/public/
```
