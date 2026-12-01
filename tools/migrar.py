#!/usr/bin/env python3
"""ETL de migracion de entradas Markdown (Hugo) a SQLite de Chyrp Lite."""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from datetime import datetime
from pathlib import Path
from typing import Any


def _parsear_front_matter(texto: str) -> tuple[dict[str, Any], str]:
    lineas = texto.splitlines()
    if not lineas or lineas[0].strip() != "---":
        return {}, texto.strip()
    meta: dict[str, Any] = {}
    idx = 1
    while idx < len(lineas) and lineas[idx].strip() != "---":
        linea = lineas[idx].strip()
        if ":" in linea:
            clave, valor = linea.split(":", 1)
            clave = clave.strip()
            valor = valor.strip()
            if valor.startswith("[") and valor.endswith("]"):
                interno = valor[1:-1].strip()
                if not interno:
                    meta[clave] = []
                else:
                    meta[clave] = [
                        item.strip().strip('"').strip("'")
                        for item in interno.split(",")
                        if item.strip()
                    ]
            elif valor.lower() in ("true", "false"):
                meta[clave] = valor.lower() == "true"
            else:
                meta[clave] = valor.strip('"').strip("'")
        idx += 1
    cuerpo = "\n".join(lineas[idx + 1 :]).strip() if idx < len(lineas) else ""
    return meta, cuerpo


def extraer(posts_dir: Path) -> list[dict[str, Any]]:
    """Lee ficheros .md de content/posts y devuelve diccionarios crudos."""
    if not posts_dir.exists():
        return []
    elementos: list[dict[str, Any]] = []
    for ruta in sorted(posts_dir.rglob("*.md")):
        if not ruta.is_file():
            continue
        meta, cuerpo = _parsear_front_matter(ruta.read_text(encoding="utf-8"))
        slug = re.sub(r"[^a-z0-9-]+", "-", ruta.stem.lower()).strip("-") or "entrada"
        tags = meta.get("tags", [])
        if not isinstance(tags, list):
            tags = [str(tags)] if tags else []
        elementos.append(
            {
                "slug": slug,
                "title": str(meta.get("title") or ruta.stem),
                "date": str(meta.get("date") or "2026-01-01"),
                "draft": bool(meta.get("draft", False)),
                "tags": [str(t) for t in tags],
                "body": cuerpo,
            }
        )
    return elementos


def normalizar_fecha(fecha_raw: str) -> str:
    """Convierte fecha a formato YYYY-MM-DD HH:MM:SS esperado por Chyrp Lite."""
    limpia = fecha_raw.strip().replace("T", " ")
    if len(limpia) == 10:
        limpia = f"{limpia} 00:00:00"
    elif len(limpia) == 16:
        limpia = f"{limpia}:00"
    try:
        dt = datetime.fromisoformat(limpia[:19])
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        return "2026-01-01 00:00:00"


def etiquetas_json(tags: list[str]) -> str:
    """Serializa etiquetas en el formato que espera Chyrp Lite (JSON)."""
    limpias = [t.strip() for t in tags if str(t).strip()]
    if not limpias:
        return "[]"
    return json.dumps({t: t for t in limpias}, ensure_ascii=False, separators=(",", ":"))


def transformar(entrada: dict[str, Any], user_id: int = 1) -> dict[str, Any]:
    """Funcion pura: transforma una entrada extraida en filas para Chyrp Lite."""
    slug = re.sub(r"[^a-z0-9-]+", "-", str(entrada["slug"]).lower()).strip("-") or "entrada"
    status = "draft" if entrada.get("draft") else "public"
    post_row = {
        "feather": "text",
        "clean": slug,
        "url": slug,
        "pinned": 0,
        "status": status,
        "user_id": user_id,
        "created_at": normalizar_fecha(str(entrada.get("date", ""))),
        "updated_at": "1000-01-01 00:00:00",
    }
    attrs = [
        ("title", str(entrada.get("title", ""))),
        ("body", str(entrada.get("body", ""))),
        ("tags", etiquetas_json(list(entrada.get("tags", [])))),
    ]
    return {"post": post_row, "attributes": attrs}


def _validar_bd_chyrp(conn: sqlite3.Connection) -> None:
    tablas = {
        row[0]
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    }
    if not {"posts", "post_attributes"}.issubset(tablas):
        raise RuntimeError("La base de datos destino no parece de Chyrp Lite")


def cargar(
    conn: sqlite3.Connection,
    items: list[dict[str, Any]],
    *,
    simulacro: bool = False,
) -> dict[str, int]:
    """Inserta entradas nuevas en una transaccion idempotente por clean."""
    _validar_bd_chyrp(conn)
    stats = {"leidas": len(items), "nuevas": 0, "omitidas": 0}

    with conn:
        for item in items:
            clean = item["post"]["clean"]
            existe = conn.execute(
                "SELECT 1 FROM posts WHERE clean = ? LIMIT 1",
                (clean,),
            ).fetchone()
            if existe:
                stats["omitidas"] += 1
                print(f"omitida   {clean}")
                continue

            if simulacro:
                stats["nuevas"] += 1
                print(f"simulada  {clean}")
                continue

            p = item["post"]
            cur = conn.execute(
                """
                INSERT INTO posts (feather, clean, url, pinned, status, user_id, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    p["feather"],
                    p["clean"],
                    p["url"],
                    p["pinned"],
                    p["status"],
                    p["user_id"],
                    p["created_at"],
                    p["updated_at"],
                ),
            )
            post_id = cur.lastrowid
            for nombre, valor in item["attributes"]:
                conn.execute(
                    "INSERT INTO post_attributes (post_id, name, value) VALUES (?, ?, ?)",
                    (post_id, nombre, valor),
                )
            stats["nuevas"] += 1
            print(f"creada    {clean}")

    return stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Migrar Markdown a SQLite de Chyrp Lite")
    parser.add_argument("--destino", required=True, help="Ruta a la base de datos SQLite")
    parser.add_argument("--origen", default="content/posts", help="Directorio de .md")
    parser.add_argument("--user-id", type=int, default=1, help="ID de autor en users")
    parser.add_argument("--simulacro", action="store_true", help="No escribe en la BD")
    args = parser.parse_args(argv)

    destino = Path(args.destino)
    if not destino.exists():
        print(f"migrar.py: no existe {destino}", file=sys.stderr)
        return 1

    extraidos = extraer(Path(args.origen))
    transformados = [transformar(e, user_id=args.user_id) for e in extraidos]

    conn = sqlite3.connect(str(destino))
    try:
        stats = cargar(conn, transformados, simulacro=args.simulacro)
    except RuntimeError as exc:
        print(f"migrar.py: {exc}", file=sys.stderr)
        return 1
    finally:
        conn.close()

    print(
        f"migrar: {stats['leidas']} entradas leídas, "
        f"{stats['nuevas']} nuevas, {stats['omitidas']} ya estaban"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
