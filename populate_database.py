import argparse
import os
import sqlite3
from contextlib import closing
from data.repositories.observations import import_observations
from data.repositories import damagerepo
from data.repositories import synonymrepo
from data.repositories import eventrepo
from data.repositories import palmrepo
from data.repositories import palmsynonymrepo
from data.repositories import cycadrepo
from data.repositories import locationrepo

def main():
    parser = argparse.ArgumentParser(
        description="Import the cold hardiness master data to Sqlite."
    )
    parser.add_argument(
        "-p",
        "--path",
        help="Specify the database full path. Default: PALMHARDINESS_DB or palmhardiness.db",
        default=os.environ.get("PALMHARDINESS_DB", "palmhardiness.db"),
        required=False
    )
    parser.add_argument(
        "-e",
        "--excel",
        help="Specify the excel file path.",
        required=False
    )
    parser.add_argument(
        "-l",
        "--location",
        help="Geolocate locations in the database.",
        action="store_true",
        required=False
    )

    args = parser.parse_args()

    if args.excel is not None:
        perform_import(args.excel, args.path)
    
    if args.location:
        locations_without_latlon = locationrepo.read_locations_without_latlon(args.path)
        locationrepo.populate_latlon(args.path, locations_without_latlon)
        #locationrepo.populate_hrap(args.path)
    

def perform_import(excel_path, database_path):
    with closing(sqlite3.connect(database_path)) as db:
        if "ZoneName" not in {row[1] for row in db.execute("PRAGMA table_info(Cycad)")}:
            raise ValueError("Run prepare_database.py on a new database before importing.")
        if db.execute("SELECT 1 FROM Damage LIMIT 1").fetchone():
            raise ValueError("Use a freshly prepared database to avoid duplicate imports.")
    damages = damagerepo.read_from_excel(excel_path, "Damage_tbl")
    damagerepo.write_to_database(database_path, damages)

    synonyms = synonymrepo.read_from_excel(excel_path, "Synonyms_tbl")
    synonymrepo.write_to_database(database_path, synonyms)

    events = eventrepo.read_from_excel(excel_path, "Events_tbl", 3)
    eventrepo.write_to_database(database_path, events)

    palms = palmrepo.read_from_excel(excel_path, "Palms_tbl")
    palmrepo.write_to_database(database_path, palms)

    palmsynonymrepo.connect(database_path)

    cycads = cycadrepo.read_from_excel(excel_path, "Cycads_tbl")
    cycadrepo.write_to_database(database_path, cycads)

    import_observations(excel_path, database_path)

    locations = locationrepo.read_locations_from_other_tables(database_path)
    known = [location for location in locations if location.country]
    if len(known) != len(locations):
        print(f"Records with unknown country excluded from map: {len(locations) - len(known)}")
    locationrepo.write_to_database_and_wire_up(database_path, known)
    with closing(sqlite3.connect(database_path)) as db:
        if db.execute("PRAGMA foreign_key_check").fetchone():
            raise ValueError("Import contains invalid references")


if __name__ == "__main__":
    main()
