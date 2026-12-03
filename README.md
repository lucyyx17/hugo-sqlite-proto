# Migracion de Chyrp Lite de SQLite a MariaDB (SGBD P1.3)

Migracion de datos de Chyrp Lite desde SQLite (~/chyrp-datos/blog.sqlite) a MariaDB (base de datos chyrp en utf8mb4 / utf8mb4_unicode_ci) en la rama mariadb, con la instancia migrada en :8081 (~/chyrp-maria) y la de referencia de la P1.2 en :8080 (~/chyrp).

## Componentes y uso

- tools/sqlite2maria.py: filtro CLI que lee SQLite y emite SQL transaccional e idempotente (DELETE + INSERT por lotes) por stdout y resumen por stderr.
- tools/test_sqlite2maria.py: pruebas unitarias ejecutables con make test.
- Makefile: objetivo maria para generar build/chyrp.sql desde una copia del SQLite.

make test && make maria ORIGEN=$HOME/chyrp-datos/origen-p13.sqlite
