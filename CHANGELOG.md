# Changelog

## Sin publicar — mejoras para IA (inspiradas en RAGFlow)

### Añadido

- `scripts/generar_chunks.py`: troceado por artículo/sección con jerarquía y
  metadatos (`docs/corpus-chunks.jsonl`: 14 428 chunks de 215 documentos;
  `docs/chunks-estadisticas.md`).
- `docs/corpus-chunks.md`: esquema, reglas de troceado y ejemplo real.
- `validar.py` valida cobertura/ids/texto de los chunks; CI ejecuta
  `generar_chunks.py --check`.
- `scripts/generar_grafo.py`: grafo de referencias normativas extraído de
  citas literales (`docs/grafo-referencias.json`: 391 normas, 1 171 menciones,
  93 normas resueltas contra el acervo; `docs/grafo-referencias.md`).
- `validar.py` valida también el grafo (cobertura, simetría de aristas,
  contextos); CI ejecuta `generar_grafo.py --check`.


## v1.0.0 — 2026-12-26

Primera versión estructurada con metadatos normalizados, índices, búsqueda y
validación automática.

### Añadido

- `estado_vigencia` en los 215 documentos (vocabulario controlado derivado de
  `vigencia`): `vigente` 178, `jurisprudencia` 24, `informativa` 9,
  `no_determinada` 3, `derogada` 1.
- Índices generados: `docs/indice-general.md`, `docs/indice-por-area.md`,
  `docs/libros-paraguayos.md`, `docs/palabras-clave-universales.md`.
- Índice máquina-legible para IA: `docs/indice-busqueda.json` (+ bundle
  `docs/indice-busqueda.js`).
- Buscador estático: `public/search.html` y `public/index.html`.
- Scripts: `scripts/normalizar_metadatos.py`, `scripts/generar_indice.py`,
  `scripts/validar.py`, `scripts/buscar.py`.
- Documentación: `docs/esquema-metadatos.md`, `docs/busqueda-simple.md`,
  `docs/bitacora-fases.md`.
- CI: `.github/workflows/validar.yml`; `requirements-dev.txt`; `.gitattributes`.
- `.nojekyll` para que GitHub Pages sirva los `.md` y las carpetas con espacios.
- Buscador publicado en <https://fudapy.github.io/LESGILACION_PARAGUAYA_ZETTI/public/search.html>.
- `README.md`: esquema con `estado_vigencia` y sección «Índices, Búsqueda y
  Validación».

### Corregido

- `tipo` normalizado al vocabulario canónico del README en 30 documentos.
- `url_fuente` con comillas escapadas corregidas en 22 documentos.

### Notas

- No se modificó el cuerpo de los documentos ni el texto original de
  `vigencia`.
- No se añadieron campos que el acervo no tenía (`area`, `fecha_promulgacion`,
  `numero_gaceta`); `fuero` cumple el rol de área.
- Las 8 ramas `feat/acervo-*` se convergieron con `main` (fast-forward; mismo
  commit en todas), conservando el contenido de las 5 fichas del commit local
  `a7ad3b2` que ya estaban integradas en `main`.
