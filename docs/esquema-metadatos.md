# Esquema de metadatos — frontmatter YAML

Todos los documentos del acervo (`.md`, excepto `README.md`) comienzan con un bloque
frontmatter YAML delimitado por `---`. Este esquema es el que valida
`scripts/validar.py` y el que indexa `scripts/generar_indice.py`.

## Campos obligatorios

| Campo | Tipo | Formato / valores permitidos | Ejemplo |
|---|---|---|---|
| `titulo` | string | Título oficial del documento (único en todo el acervo) | `"Ley N° 1334/1998 — De Defensa del Consumidor y del Usuario"` |
| `tipo` | enum | `LEY`, `CODIGO`, `CONSTITUCION NACIONAL`, `ACORDADA`, `JURISPRUDENCIA`, `DOCTRINA`, `TRATADO INTERNACIONAL`, `RESOLUCION`, `OTRO` | `"LEY"` |
| `fuero` | enum | Uno de los 9 fueros (ver vocabulario) y debe coincidir con la carpeta de primer nivel | `"CIVIL Y COMERCIAL"` |
| `numero_norma` | string | Identificador oficial de la norma o resolución | `"Ley N° 1334/1998"` |
| `fuente` | string | Entidad / portal oficial de origen | `"BACN — Biblioteca y Archivo del Congreso de la Nación"` |
| `url_fuente` | URL http(s) | Enlace directo a la fuente primaria (sin comillas escapadas) | `"https://www.bacn.gov.py/leyes-paraguayas/897/..."` |
| `vigencia` | string | Texto original libre sobre el estado de vigencia (no se modificó) | `"Vigente, con modificaciones (Ley N° 5427/2015...)"` |
| `estado_vigencia` | enum | `vigente`, `derogada`, `jurisprudencia`, `informativa`, `no_determinada` | `"vigente"` |
| `actualizado` | fecha | `YYYY-MM-DD` | `"2026-11-27"` |

## Vocabulario de `uso` / `fuero` (9 libros del acervo)

1. `CIVIL Y COMERCIAL`
2. `CONTENCIOSO ADMINISTRATIVO`
3. `JUSTICIA DE PAZ`
4. `LABORAL`
5. `LEYES ESPECIALES Y TRANSVERSALES`
6. `NIÑEZ Y ADOLESCENCIA`
7. `PENAL`
8. `SALA CONSTITUCIONAL`
9. `TRIBUNAL DE CUENTAS`

## Vocabulario de `tipo` (normalizado)

El README define 9 valores canónicos. En la normalización del 2026-12-26 se
llevaron los valores libres heredados al valor canónico correspondiente:

| Valor anterior (no canónico) | Valor canónico |
|---|---|
| `Código de fondo`, `Código orgánico`, `Código procesal`, `Código de forma`, `Ley orgánica del Poder Judicial` | `CODIGO` |
| `Doctrina judicial sistematizada` | `DOCTRINA` |
| `Acordada de la Corte Suprema de Justicia` | `ACORDADA` |
| `Ficha de jurisprudencia` | `JURISPRUDENCIA` |
| `Tratado internacional aprobado por ley` | `TRATADO INTERNACIONAL` |
| `Índice de jurisprudencia`, `Índice analítico de acordadas`, `Perfil institucional y análisis de datos publicados`, `Cuadro sinóptico de consulta`, `Guía de fuentes`, `Guía metodológica de consulta`, `CUADRO` | `OTRO` |

## `estado_vigencia`: regla de derivación (determinista)

Se deriva del texto existente de `vigencia` (sin inventar datos), en este orden:

| Condición sobre `vigencia` (minúsculas) | `estado_vigencia` |
|---|---|
| empieza con `vigente` | `vigente` |
| empieza con `derogada` | `derogada` |
| contiene `índice`, `perfil`, `guía` o `síntesis`, o `criterios correspondientes` | `informativa` |
| contiene `resolución judicial`, `fallo`, `fallos`, `publicado;`, `criterio` o `doctrina constitucional` | `jurisprudencia` |
| contiene `no localizado`, `pendiente de cotejo`, o es exactamente `no determinada` | `no_determinada` |
| contiene `aplicable conforme` | `vigente` |
| (cualquier otro caso) | `no_determinada` |

Distribución al 2026-12-26 (215 documentos):

| estado_vigencia | Documentos |
|---|---:|
| vigente | 178 |
| jurisprudencia | 24 |
| informativa | 9 |
| no_determinada | 3 |
| derogada | 1 |

El campo `vigencia` original se conserva intacto como detalle.

## Correcciones aplicadas al normalizar

- Se corrigieron **22** valores de `url_fuente` que tenían comillas escapadas
  (`\"https://...\"`) y dejaban la URL inservible; ahora son `"https://..."`.
- Se agregó `estado_vigencia` a los **215** documentos.
- Se normalizó `tipo` en **30** documentos.

## Herramientas

| Script | Función |
|---|---|
| `scripts/normalizar_metadatos.py` | normaliza `tipo`, corrige `url_fuente` y agrega `estado_vigencia` (idempotente) |
| `scripts/generar_indice.py` | regenera los índices de `docs/` a partir del frontmatter |
| `scripts/validar.py` | valida el esquema y la coherencia; exit 1 si hay errores |
| `scripts/buscar.py` | búsqueda CLI sobre `docs/indice-busqueda.json` |

Comandos:

```bash
python3 scripts/validar.py
python3 scripts/generar_indice.py
python3 scripts/buscar.py "defensa del consumidor"
```
