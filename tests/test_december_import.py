"""Run with PALM_WORKBOOK pointing at the December 6, 2026 workbook."""
from collections import Counter
from contextlib import closing
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest

import openpyxl

from app import app
from populate_database import perform_import
from prepare_database import create_tables


@unittest.skipUnless(os.getenv("PALM_WORKBOOK"), "Set PALM_WORKBOOK for the full import")
class DecemberImport(unittest.TestCase):
    def test_workbook_to_browser(self):
        workbook = os.environ["PALM_WORKBOOK"]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.db"
            create_tables(path)
            perform_import(workbook, path)
            with closing(sqlite3.connect(path)) as db, closing(
                openpyxl.load_workbook(workbook, read_only=True)
            ) as book:
                self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
                for plant, total in (("Palm", 6463), ("Cycad", 315)):
                    rows = book[f"{plant}Obs_tbl"].iter_rows(min_row=2, values_only=True)
                    expected = Counter((int(r[1]), float(r[6]), int(r[7]), int(r[10])) for r in rows)
                    actual = Counter(db.execute(f"""
                        SELECT p.LegacyId, o.LowTemp, d.LegacyId, COALESCE(e.LegacyId, 0)
                        FROM {plant}Observation o
                        JOIN {plant} p ON p.Id = o.{plant}Id
                        JOIN Damage d ON d.Id = o.DamageId
                        LEFT JOIN Event e ON e.Id = o.EventId
                    """))
                    self.assertEqual(sum(actual.values()), total)
                    self.assertEqual(actual, expected)
                self.assertEqual(db.execute("""
                    SELECT COUNT(*) FROM PalmSynonym ps
                    JOIN Palm p ON p.Id = ps.PalmId
                    JOIN Synonym s ON s.Id = ps.SynonymId AND s.PalmLegacyId = p.LegacyId
                """).fetchone(), (134,))
                self.assertEqual(db.execute("""
                    SELECT SUM(Survived30Count) FROM v_palm_temps
                """).fetchone(), db.execute("""
                    SELECT COUNT(*) FROM PalmObservation o JOIN Damage d ON d.Id = o.DamageId
                    WHERE LowTemp <= 30 AND d.LegacyId NOT IN (7, 9)
                """).fetchone())

            self.addCleanup(app.config.update, Database=app.config["Database"])
            app.config["Database"] = str(path)
            with app.test_client() as client:
                reports = client.get("/api/palm/1/observations").get_json()
                self.assertEqual(len(reports), 5)
                self.assertIn(("Leu Gardens Feb2026", 24),
                              [(r["eventname"], r["lowtemp"]) for r in reports])
                self.assertIn(b"9b", client.get("/cycad/1").data)
                self.assertEqual(client.get("/api/event/").get_json()["meta"]["total_results"], 118)
