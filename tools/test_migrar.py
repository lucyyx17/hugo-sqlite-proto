"""Pruebas unitarias para funciones puras de tools/migrar.py."""

import unittest

from tools.migrar import etiquetas_json, normalizar_fecha, transformar


class TestMigrarPuras(unittest.TestCase):
    def test_normalizar_fecha(self):
        self.assertEqual(normalizar_fecha("2026-10-27"), "2026-10-27 00:00:00")
        self.assertEqual(normalizar_fecha("2026-10-27T14:30:00"), "2026-10-27 14:30:00")

    def test_etiquetas_json(self):
        self.assertEqual(etiquetas_json([]), "[]")
        self.assertEqual(
            etiquetas_json(["prueba", "sql"]),
            '{"prueba":"prueba","sql":"sql"}',
        )

    def test_transformar_borrador_y_publico(self):
        res_pub = transformar(
            {
                "slug": "hola-hugo",
                "title": "Hola, Hugo",
                "date": "2026-10-27",
                "draft": False,
                "tags": ["hugo"],
                "body": "Texto",
            },
            user_id=1,
        )
        self.assertEqual(res_pub["post"]["clean"], "hola-hugo")
        self.assertEqual(res_pub["post"]["status"], "public")
        self.assertEqual(res_pub["post"]["updated_at"], "1000-01-01 00:00:00")

        res_draft = transformar(
            {
                "slug": "borrador-test",
                "title": "Borrador",
                "date": "2026-10-28",
                "draft": True,
                "tags": [],
                "body": "Borrador",
            }
        )
        self.assertEqual(res_draft["post"]["status"], "draft")


if __name__ == "__main__":
    unittest.main()
