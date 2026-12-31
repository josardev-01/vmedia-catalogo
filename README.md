# Vmedia Cine

[Catálogo HTTPS para Vmedia](https://raw.githubusercontent.com/josardev-01/vmedia-catalogo/main/movies.json)

El flujo de GitHub Actions revisa fuentes públicas de películas cada seis horas. Solo se guardan fichas y enlaces. Los servidores de origen controlan la disponibilidad regional y pueden retirar videos. La fecha de revisión no garantiza que todos los enlaces sigan activos. El catálogo conserva la última versión si todos los índices fallan.

Para ejecutar una revisión manual, abrí Actions → Actualizar cine → Run workflow. En local, ejecutá python3 publish.py con Python 3.11 o posterior.
