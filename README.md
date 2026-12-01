# SGBD - P1.2: Migracion de Hugo + SQLite a Chyrp Lite + SQLite

Trabajo realizado en la rama `chyrp-lite` sobre el fork de `hugo-sqlite-proto`.

## Cambios principales
- `tools/migrar.py`: script ETL (`extraer`, `transformar`, `cargar`) con transaccion (`with conn:`), simulacion (`--simulacro`) e idempotencia por `clean`.
- `tools/test_migrar.py`: pruebas unitarias para funciones puras (`normalizar_fecha`, `etiquetas_json`, `transformar`).
- `Makefile`: anadidos objetivos `test` y `migrar` (ademas de `test` y `migrar` en `.PHONY`).
