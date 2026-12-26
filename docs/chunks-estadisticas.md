# Estadísticas del corpus troceado (chunks)

> Generado automáticamente por `scripts/generar_chunks.py`. Cada chunk es una porción literal de un documento del acervo; no se agregó texto que no estuviera en el documento original.

- **Documentos:** 215
- **Chunks totales:** 14428
- **Chunks de artículo:** 13215
- **Documentos sin marcadores de artículo** (troceados por encabezados): 93
- **Tamaño de chunk (caracteres):** mínimo 6, mediana 374, percentil 95 1595, máximo 6000
- **Límite de troceado:** 6000 caracteres por chunk, solapamiento 300 en cortes de textos largos.

### Chunks por tipo de fragmento

| Valor | Chunks |
|---|---:|
| articulo | 13215 |
| seccion | 962 |
| preambulo | 251 |

### Chunks por fuero

| Valor | Chunks |
|---|---:|
| CIVIL Y COMERCIAL | 5602 |
| CONTENCIOSO ADMINISTRATIVO | 1962 |
| JUSTICIA DE PAZ | 158 |
| LABORAL | 743 |
| LEYES ESPECIALES Y TRANSVERSALES | 2584 |
| NIÑEZ Y ADOLESCENCIA | 683 |
| PENAL | 1671 |
| SALA CONSTITUCIONAL | 679 |
| TRIBUNAL DE CUENTAS | 346 |

### Chunks por tipo de documento

| Valor | Chunks |
|---|---:|
| CODIGO | 7452 |
| LEY | 5177 |
| TRATADO INTERNACIONAL | 1060 |
| CONSTITUCION NACIONAL | 313 |
| JURISPRUDENCIA | 172 |
| OTRO | 100 |
| DOCTRINA | 80 |
| ACORDADA | 64 |
| RESOLUCION | 10 |

### Documentos con más chunks

| Documento | Chunks |
|---|---:|
| CIVIL Y COMERCIAL/Codigos/codigo-civil-libro-3-contratos-y-fuentes-obligaciones.md | 1178 |
| CIVIL Y COMERCIAL/Codigos/codigo-procesal-civil-ley-1337-1988-texto-integro.md | 813 |
| CIVIL Y COMERCIAL/Codigos/codigo-civil-libro-4-derechos-reales.md | 568 |
| PENAL/Codigos/codigo-procesal-penal-ley-1286-1998-texto-integro.md | 508 |
| LEYES ESPECIALES Y TRANSVERSALES/Agrario Rural y Ambiental/ley-1248-1931-codigo-rural.md | 429 |
| CONTENCIOSO ADMINISTRATIVO/Codigos/codigo-organizacion-judicial-ley-879-1981-tribunal-de-cuentas.md | 422 |
| LABORAL/Codigos/codigo-del-trabajo-ley-213-1993-texto-integro.md | 419 |
| CIVIL Y COMERCIAL/Codigos/codigo-de-organizacion-judicial-ley-879-1981-texto-integro.md | 400 |
| CIVIL Y COMERCIAL/Codigos/codigo-civil-libro-2-hechos-actos-juridicos-y-obligaciones.md | 398 |
| CIVIL Y COMERCIAL/Codigos/codigo-civil-libro-5-sucesiones-y-disposiciones-finales.md | 365 |

### Documentos sin marcadores de artículo

Se trocean por encabezados Markdown (H2-H6) o, si no los hay, por párrafos hasta el límite de caracteres. Son principalmente jurisprudencia, doctrina, índices y acordadas.

| Documento |
|---|
| CIVIL Y COMERCIAL/Acordadas Judiciales/indice-acordadas-civil-y-comercial.md |
| CIVIL Y COMERCIAL/Doctrinas Judiciales Paraguay/fuentes-oficiales-de-doctrina-judicial.md |
| CIVIL Y COMERCIAL/Doctrinas Judiciales Paraguay/institutos-doctrinales-sala-civil-2026.md |
| CIVIL Y COMERCIAL/Jurisprudencia CSJ/acuerdo-sentencia-31-2026-britez-c-medina-articulo-782-compraventa-plazos.md |
| CIVIL Y COMERCIAL/Jurisprudencia CSJ/acuerdo-sentencia-41-2026-rojas-c-villalba-rescision-contrato-obra.md |
| CIVIL Y COMERCIAL/Jurisprudencia CSJ/acuerdo-sentencia-60-2026-martinez-c-la-consolidada-seguro-intereses.md |
| CIVIL Y COMERCIAL/Jurisprudencia CSJ/acuerdo-sentencia-64-2026-mercopar-c-petropar-transporte-fluvial.md |
| CIVIL Y COMERCIAL/Jurisprudencia CSJ/acuerdo-sentencia-79-2026-ara-pora-c-petrosur-danos-locacion-mejoras.md |
| CIVIL Y COMERCIAL/Jurisprudencia CSJ/como-consultar-la-base-de-jurisprudencia-de-la-csj.md |
| CIVIL Y COMERCIAL/Otros Relacionados/cuadro-plazos-procesales-civil-y-comercial-paraguay.md |
| CIVIL Y COMERCIAL/Otros Relacionados/cuadro-prescripciones-codigo-civil-paraguayo.md |
| CIVIL Y COMERCIAL/SALA CIVIL Y COMERCIAL/indice-tematico-resoluciones-sala-civil-2026.md |
| CIVIL Y COMERCIAL/SALA CIVIL Y COMERCIAL/perfil-y-actividad-registrada-de-la-sala-civil.md |
| CONTENCIOSO ADMINISTRATIVO/Acordadas Judiciales/indice-acordadas-tribunal-de-cuentas-y-contencioso.md |
| CONTENCIOSO ADMINISTRATIVO/Doctrinas Judiciales Paraguay/institutos-doctrinales-derecho-administrativo-paraguayo.md |
| CONTENCIOSO ADMINISTRATIVO/Jurisprudencia CSJ/acuerdo-sentencia-1013-2012-masily-dncp.md |
| CONTENCIOSO ADMINISTRATIVO/Jurisprudencia CSJ/acuerdo-sentencia-1030-2012-coomecipar-creditos-fiscales.md |
| CONTENCIOSO ADMINISTRATIVO/Jurisprudencia CSJ/acuerdo-sentencia-45-2014-yaguarete-pora-plazo-extemporaneidad.md |
| CONTENCIOSO ADMINISTRATIVO/Jurisprudencia CSJ/acuerdo-sentencia-702-2012-prourbe-nulidad-administrativa.md |
| CONTENCIOSO ADMINISTRATIVO/Jurisprudencia CSJ/acuerdo-sentencia-982-2012-aguilera-vazquez-sancion.md |
| CONTENCIOSO ADMINISTRATIVO/Jurisprudencia CSJ/indice-jurisprudencia-contencioso-administrativo.md |
| CONTENCIOSO ADMINISTRATIVO/Otros Relacionados/cuadro-plazos-procedimiento-administrativo-y-contencioso-paraguay.md |
| JUSTICIA DE PAZ/Acordadas Judiciales/acordada-1305-2019-implementacion-ley-6059-justicia-de-paz.md |
| JUSTICIA DE PAZ/Acordadas Judiciales/acordada-1506-2021-protocolo-atencion-violencia-domestica-juzgados-de-paz.md |
| JUSTICIA DE PAZ/Acordadas Judiciales/indice-acordadas-justicia-de-paz.md |
| JUSTICIA DE PAZ/Doctrinas Judiciales Paraguay/fuentes-y-criterios-doctrinales-justicia-de-paz.md |
| JUSTICIA DE PAZ/Doctrinas Judiciales Paraguay/institutos-doctrinales-justicia-de-paz-paraguay.md |
| JUSTICIA DE PAZ/Jurisprudencia CSJ/auto-interlocutorio-1170-2025-competencia-desalojo-cuantia-y-territorio.md |
| JUSTICIA DE PAZ/Jurisprudencia CSJ/auto-interlocutorio-1848-2024-nulidad-notificaciones-juicio-ejecutivo.md |
| JUSTICIA DE PAZ/Jurisprudencia CSJ/auto-interlocutorio-1967-2023-medidas-proteccion-violencia-domestica-ley-1600.md |
| JUSTICIA DE PAZ/Jurisprudencia CSJ/auto-interlocutorio-601-2025-conflicto-competencia-juzgados-de-paz-interdicto.md |
| JUSTICIA DE PAZ/Jurisprudencia CSJ/como-consultar-jurisprudencia-justicia-de-paz-csj.md |
| JUSTICIA DE PAZ/Otros Relacionados/cuadro-competencia-cuantia-y-plazos-justicia-de-paz.md |
| JUSTICIA DE PAZ/Tratados Internacionales/convencion-belem-do-para-ley-605-1995-violencia-contra-la-mujer.md |
| JUSTICIA DE PAZ/Tratados Internacionales/reglas-de-brasilia-acceso-a-la-justicia-csj.md |
| LABORAL/Acordadas Judiciales/indice-acordadas-fuero-laboral.md |
| LABORAL/Codigos/codigo-procesal-del-trabajo-ley-742-1961.md |
| LABORAL/Doctrinas Judiciales Paraguay/institutos-doctrinales-derecho-laboral-paraguayo.md |
| LABORAL/Jurisprudencia CSJ/ays-154-2026-despido-causal-invocada-y-ofrecimiento-de-indemnizacion.md |
| LABORAL/Jurisprudencia CSJ/ays-224-2005-prescripcion-y-apelacion-de-excepciones-cpt.md |
| LABORAL/Jurisprudencia CSJ/ays-372-2001-primacia-de-la-realidad.md |
| LABORAL/Jurisprudencia CSJ/ays-441-2023-inversion-de-la-carga-de-la-prueba.md |
| LABORAL/Jurisprudencia CSJ/ays-457-2026-carga-probatoria-del-despido-y-estabilidad.md |
| LABORAL/Jurisprudencia CSJ/ays-65-2008-contrato-de-servicios-y-contrato-de-trabajo.md |
| LABORAL/Jurisprudencia CSJ/ays-770-2015-proteccion-de-la-mujer-embarazada.md |
| LABORAL/Otros Relacionados/cuadro-plazos-prescripciones-e-indemnizaciones-laborales-paraguay.md |
| NIÑEZ Y ADOLESCENCIA/Acordadas Judiciales/acordada-1049-2016-instructivo-restitucion-internacional-menores-csj.md |
| NIÑEZ Y ADOLESCENCIA/Acordadas Judiciales/acordada-951-2015-protocolo-camara-gesell-declaracion-nna.md |
| NIÑEZ Y ADOLESCENCIA/Acordadas Judiciales/indice-acordadas-ninez-y-adolescencia.md |
| NIÑEZ Y ADOLESCENCIA/Doctrinas Judiciales Paraguay/fuentes-y-principios-rectores-derecho-ninez-paraguay.md |
| NIÑEZ Y ADOLESCENCIA/Doctrinas Judiciales Paraguay/institutos-doctrinales-ninez-y-adolescencia-paraguay.md |
| NIÑEZ Y ADOLESCENCIA/Jurisprudencia CSJ/acuerdo-y-sentencia-122-2020-sala-civil-prestacion-alimentos.md |
| NIÑEZ Y ADOLESCENCIA/Jurisprudencia CSJ/acuerdo-y-sentencia-291-2021-sala-constitucional-interes-superior-nino.md |
| NIÑEZ Y ADOLESCENCIA/Jurisprudencia CSJ/auto-interlocutorio-1907-2025-sala-constitucional-medida-cautelar-ninez.md |
| NIÑEZ Y ADOLESCENCIA/Jurisprudencia CSJ/auto-interlocutorio-564-2024-sala-civil-competencia-fuero-ninez.md |
| NIÑEZ Y ADOLESCENCIA/Jurisprudencia CSJ/como-consultar-jurisprudencia-ninez-y-adolescencia-csj.md |
| NIÑEZ Y ADOLESCENCIA/Leyes Vigentes/ley-5659-2016-promocion-buen-trato-crianza-positiva.md |
| NIÑEZ Y ADOLESCENCIA/Otros Relacionados/cuadro-procedimientos-y-plazos-ninez-y-adolescencia-paraguay.md |
| PENAL/Acordadas Judiciales/indice-acordadas-fuero-penal.md |
| PENAL/Doctrinas Judiciales Paraguay/institutos-doctrinales-derecho-penal-y-procesal-penal-paraguayo.md |
| PENAL/JUECES DE EJECUCION/competencia-y-beneficios-juzgados-de-ejecucion-penal.md |
| PENAL/JUEZ PENAL DE GARANTIAS/competencia-y-atribuciones-juez-penal-de-garantias.md |
| PENAL/Jurisprudencia CSJ/acuerdo-sentencia-279-2009-admisibilidad-casacion.md |
| PENAL/Jurisprudencia CSJ/acuerdo-sentencia-353-2026-extincion-accion-penal.md |
| PENAL/Jurisprudencia CSJ/acuerdo-sentencia-951-2019-fundamentacion-sentencia.md |
| PENAL/Jurisprudencia CSJ/indice-jurisprudencia-penal.md |
| PENAL/Otros Relacionados/cuadro-plazos-procesales-y-prescripcion-penal-paraguay.md |
| PENAL/SALA PENAL/acuerdo-sentencia-1021-2019-querella-adhesiva.md |
| PENAL/SALA PENAL/acuerdo-sentencia-628-2001-prision-preventiva.md |
| PENAL/TRIBUNALES DE SENTENCIA/juicio-oral-y-publico-tribunales-de-sentencia-cpp.md |
| PENAL/Tratados Internacionales/convencion-viena-1988-trafico-ilicito-estupefacientes-ley-16-1990.md |
| SALA CONSTITUCIONAL/Acordadas Judiciales/indice-acordadas-sala-constitucional.md |
| SALA CONSTITUCIONAL/Doctrinas Judiciales Paraguay/fuentes-y-principios-rectores-justicia-constitucional.md |
| SALA CONSTITUCIONAL/Doctrinas Judiciales Paraguay/institutos-doctrinales-derecho-constitucional-paraguayo.md |
| SALA CONSTITUCIONAL/Jurisprudencia CSJ/acuerdo-y-sentencia-244-2023-sala-constitucional-amparo-requisitos-admisibilidad.md |
| SALA CONSTITUCIONAL/Jurisprudencia CSJ/acuerdo-y-sentencia-291-2021-sala-constitucional-arbitrariedad-sentencia.md |
| SALA CONSTITUCIONAL/Jurisprudencia CSJ/acuerdo-y-sentencia-508-2025-sala-constitucional-efecto-inter-partes-ley.md |
| SALA CONSTITUCIONAL/Jurisprudencia CSJ/auto-interlocutorio-1907-2025-sala-constitucional-medida-cautelar-suspension-efectos.md |
| SALA CONSTITUCIONAL/Jurisprudencia CSJ/auto-interlocutorio-1967-2023-sala-constitucional-rechazo-in-limine.md |
| SALA CONSTITUCIONAL/Jurisprudencia CSJ/auto-interlocutorio-434-2024-sala-constitucional-rechazo-in-limine-art-12.md |
| SALA CONSTITUCIONAL/Jurisprudencia CSJ/como-consultar-jurisprudencia-sala-constitucional-csj.md |
| SALA CONSTITUCIONAL/Otros Relacionados/cuadro-garantias-constitucionales-y-plazos-paraguay.md |
| TRIBUNAL DE CUENTAS/Acordadas Judiciales/indice-acordadas-tribunal-de-cuentas.md |
| TRIBUNAL DE CUENTAS/Codigos/ley-1462-1935-procedimiento-tribunal-de-cuentas.md |
| TRIBUNAL DE CUENTAS/Doctrinas Judiciales Paraguay/institutos-doctrinales-tribunal-de-cuentas-paraguay.md |
| TRIBUNAL DE CUENTAS/Jurisprudencia CSJ/acuerdo-y-sentencia-26-2025-sala-penal-actos-definitivos-vs-tramite.md |
| TRIBUNAL DE CUENTAS/Jurisprudencia CSJ/acuerdo-y-sentencia-324-2025-sala-penal-plazo-18-dias-caducidad-instancia.md |
| TRIBUNAL DE CUENTAS/Jurisprudencia CSJ/acuerdo-y-sentencia-346-2025-sala-penal-recurso-apelacion-tribunal-cuentas.md |
| TRIBUNAL DE CUENTAS/Jurisprudencia CSJ/acuerdo-y-sentencia-351-2025-sala-penal-competencia-tribunal-cuentas-cgr.md |
| TRIBUNAL DE CUENTAS/Jurisprudencia CSJ/acuerdo-y-sentencia-46-2008-tribunal-cuentas-juzgamiento-cuentas-inversion.md |
| TRIBUNAL DE CUENTAS/Jurisprudencia CSJ/como-consultar-jurisprudencia-tribunal-de-cuentas-csj.md |
| TRIBUNAL DE CUENTAS/Leyes Vigentes/ley-2248-2003-modifica-art-30-coj-tribunal-de-cuentas.md |
| TRIBUNAL DE CUENTAS/Otros Relacionados/cuadro-organizacion-salas-competencia-y-plazos-tribunal-de-cuentas.md |

