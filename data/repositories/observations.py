"""Import the workbook's ID-based tables. Botanical names need not be unique."""
from contextlib import closing
from datetime import datetime, timezone
import sqlite3

import openpyxl

from util.string import clean


def import_observations(excel_path, database_path):
    with closing(openpyxl.load_workbook(excel_path, read_only=True)) as book, \
            closing(sqlite3.connect(database_path)) as db, db:
        db.execute("PRAGMA foreign_keys = ON")
        events = dict(db.execute("SELECT LegacyId, Id FROM Event"))
        events[0] = None  # The workbook reserves event zero for standalone reports.
        damages = dict(db.execute("SELECT LegacyId, Id FROM Damage"))
        for plant in ("Palm", "Cycad"):
            plants = dict(db.execute(f"SELECT LegacyId, Id FROM {plant}"))
            sheet = book[f"{plant}Obs_tbl"]
            rows = sheet.values
            headers = next(rows)
            timestamp = datetime.now(timezone.utc).isoformat(sep=" ")
            count = 0
            for number, values in enumerate(rows, 2):
                if all(value is None for value in values):
                    continue
                row = dict(zip(headers, values))
                try:
                    event = int(row["Event_ID"] or 0)
                    db.execute(f"""
                        INSERT INTO {plant}Observation
                        ({plant}Id, WhoReported, City, State, Country, LowTemp,
                         DamageId, EventId, EventLegacyId, Description, Source,
                         LastModified, WhoModified)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Excel Importer')
                    """, (
                        plants[int(row[f"{plant}_ID"])], clean(row["Reported_By"]),
                        clean(row["City"]), clean(row["State"]), clean(row["Country"]),
                        float(row["Low_Temp"]), damages[int(row["Result"])],
                        events[event], event, clean(row["Description"]),
                        clean(row["Source"]), timestamp,
                    ))
                except (KeyError, TypeError, ValueError, sqlite3.IntegrityError) as error:
                    raise ValueError(f"{sheet.title} row {number}: {error}") from error
                count += 1
            print(f"{sheet.title}: {count} observations")
