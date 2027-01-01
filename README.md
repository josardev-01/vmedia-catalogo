# Vmedia Cine

[Catálogo HTTPS para Vmedia](https://raw.githubusercontent.com/josardev-01/vmedia-catalogo/main/movies.json)

El flujo de GitHub Actions revisa fuentes públicas de películas cada seis horas. Solo se guardan fichas y enlaces. Los servidores de origen controlan la disponibilidad regional y pueden retirar videos. La fecha de revisión no garantiza que todos los enlaces sigan activos. El catálogo conserva la última versión si todos los índices fallan.

Para ejecutar una revisión manual, abrí Actions → Actualizar cine → Run workflow. En local, ejecutá python3 publish.py con Python 3.11 o posterior.

## Catálogo 6.7

El ciclo incluye la [Cineteca Nacional de Chile](https://cinetecanacional.gob.cl/cineteca-online/) y una [selección argentina](https://archive.org/details/peliculas-argentinas_202508). El índice chileno se recorre por lotes de tres páginas. Solo se toman enlaces HLS publicados por el reproductor de la ficha, sin guardar parámetros temporales. Se exigen largometrajes de ficción, idioma español informado por la fuente, al menos una hora de video, manifiesto completo y una variante HD. Se prueban segmentos iniciales y finales. La colección argentina se limita a los archivos probados individualmente. No se incorporan de forma automática todas las subidas de terceros.

La primera selección se comprobó desde una conexión identificada como paraguaya. Las tareas posteriores se ejecutan en GitHub, cuya ubicación puede variar. La comprobación de un fragmento no garantiza la reproducción completa ni la disponibilidad futura. Las fichas multilingües pueden incluir otros idiomas. Las películas permanecen en sus servidores originales. Vmedia 6.6.1 admite este formato sin reinstalar la aplicación.

## Selección 6.8

Se incorporan 29 títulos de 2019 a 2025 mediante archivos MP4 públicos de Internet Archive sin clave. Las emisiones de Argentina de película pueden incluir presentación y entrevistas. GitHub almacena enlaces y metadatos. Cada ciclo contrasta los índices con seleccion.json y prueba el inicio y final de cuatro archivos por turno, además de los faltantes. Los nuevos títulos requieren revisión. La disponibilidad puede variar según la red.

## Vmedia 6.9

Los canales de YouTube se publican por separado en canales.json para conservar la compatibilidad. El importador consulta Atom y Media RSS, excluye episodios y avances por título y verifica oEmbed. La calidad es adaptativa y la reproducción depende del proveedor. Se conservan hasta 500 candidatos. El audio regional se etiqueta según el título. Los archivos de Internet Archive detectados por explorar.py pasan a revisión de licencia e idioma en el registro de Actions antes de incluirse manualmente. La búsqueda de PeerTube rota cinco términos adicionales cada ciclo.

## Vmedia 7.0

Se añaden Filmelier TV LATAM, TodoCine, Adrenalina Pura TV Latam, Cine Mexicano, PelícuLAT y Rugido Films. El orden favorece títulos recientes con año de la obra revisado y audio latino anunciado o producción local identificada. El campo published solo indica la publicación del video. La reproducción depende de la región y del reproductor oficial.

## Vmedia 7.1

Se agregan Cine Emoción, Cine de Acción Total, RPLAY y Solo Películas Familiares. La selección incluye además enlaces anteriores a la ventana de novedades RSS verificados mediante oEmbed. Una fecha de publicación vacía significa que el dato no estaba disponible. El filtro desde 2022 usa el año de la obra, nunca la fecha de subida. La confirmación de oEmbed no implica disponibilidad regional ni calidad HD.

## Vmedia 7.2

La selección argentina incluye emisiones de películas desde 2010, con posibles entrevistas. Se comprobó una muestra de video y presencia de pista de audio por archivo antes de incluirlo. Quiver Distribution y Cine de Emoción se suman al seguimiento de canales. El campo audioBasis distingue idioma anunciado, estimado y sin variante confirmada. Estrenos reúne títulos con año de obra identificado desde 2022.
