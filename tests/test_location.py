from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from data.models.location import Location
from data.repositories import locationrepo
from prepare_database import create_tables


class LocationSchemaTest(unittest.TestCase):
    def test_fresh_database_stores_geocoder_result(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.db"
            create_tables(path)
            place = Location()
            place.country = "United States"
            place.city = "Orlando"
            place.id = locationrepo.write_to_database(path, place)
            place.latitude = "28.54"
            place.longitude = "-81.38"
            place.geo = "{'display_name': 'Orlando'}"
            place.when_attempted_geocode = place.last_modified
            locationrepo.update_latlon(path, place)

            with closing(sqlite3.connect(path)) as db:
                result = db.execute(
                    "SELECT Latitude, Longitude, Geo FROM Location WHERE Id = ?",
                    (place.id,),
                ).fetchone()
            self.assertEqual(result, (place.latitude, place.longitude, place.geo))
