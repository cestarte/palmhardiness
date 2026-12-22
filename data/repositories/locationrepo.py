from contextlib import closing
import sqlite3
import time
from datetime import datetime, timezone, timedelta
from data.location_rules import location_key
from data.models.location import Location
from data.queries.locationqueries import queries
from geopy.geocoders import Nominatim

def import_locations(database_path, aliases, coordinates):
    """Seed the cache and link reports without changing the workbook fields."""
    tables = {"event": "Event", "palm": "PalmObservation", "cycad": "CycadObservation"}
    timestamp = datetime.now(timezone.utc).isoformat(sep=" ")
    with closing(sqlite3.connect(database_path)) as db, db:
        db.execute("PRAGMA foreign_keys = ON")
        ids = {tuple(row[1:]): row[0] for row in db.execute(
            "SELECT Id, City, State, Country FROM Location")}

        def add(place, lat=None, lon=None):
            values = (timestamp, "Importer", lat, lon, *place)
            ids[place] = db.execute(queries["insert"], values).lastrowid

        for place, lat, lon in coordinates.values():
            if place not in ids:
                add(place, lat, lon)
            else:
                db.execute("""
                    UPDATE Location SET Latitude=?, Longitude=?, Geo=NULL,
                        LastModified=?, WhoModified='Importer'
                    WHERE Id=? AND (Latitude IS NOT ? OR Longitude IS NOT ?)
                """, (lat, lon, timestamp, ids[place], lat, lon))

        unknown = 0
        new_places = 0
        rows = db.execute(queries["get_locations_from_other_tables"]).fetchall()
        for city, state, country, source_id, source in rows:
            key = location_key(city, state, country)
            place = aliases.get(key, key)
            if not place[2]:
                unknown += 1
                continue
            saved = coordinates.get(location_key(*place))
            if saved:
                place = saved[0]
            if place not in ids:
                add(place)
                new_places += 1
            db.execute(f"UPDATE {tables[source]} SET LocationId=? WHERE Id=?",
                       (ids[place], source_id))

        # A reimport may retain obsolete spellings in the previous location cache.
        for place, location_id in ids.items():
            target = aliases.get(location_key(*place))
            if target and target != place:
                db.execute("""
                    DELETE FROM Location WHERE Id=?
                    AND NOT EXISTS (SELECT 1 FROM Event WHERE LocationId=Location.Id)
                    AND NOT EXISTS (SELECT 1 FROM PalmObservation WHERE LocationId=Location.Id)
                    AND NOT EXISTS (SELECT 1 FROM CycadObservation WHERE LocationId=Location.Id)
                """, (location_id,))
        missing = db.execute("""
            SELECT City, State, Country FROM Location
            WHERE Latitude IS NULL OR Longitude IS NULL ORDER BY Country, State, City
        """).fetchall()
    print(f"Records with unknown country excluded from map: {unknown}")
    print(f"New places outside coordinate CSV: {new_places}")
    print(f"Locations missing coordinates: {len(missing)}")
    for place in missing:
        print("  " + ", ".join(filter(None, place)))


def write_to_database(database_path:str, location:Location) -> int:
    try:
        con = sqlite3.connect(
            database_path, detect_types=sqlite3.PARSE_DECLTYPES | sqlite3.PARSE_COLNAMES
        )
        cur = con.cursor()
        data = (
            location.last_modified.isoformat(sep=" "),
            location.who_modified,
            location.latitude,
            location.longitude,
            location.city,
            location.state,
            location.country
        )
        cur.execute(
            queries['insert'],
            data,
        )
        con.commit()
        return cur.lastrowid
    except sqlite3.Error as error:
        print("Error while reading location fields from sqlite observation & event tables...", error)
    finally:
        if con:
            con.close()

def read_locations_without_latlon(database_path:str) -> list[Location]:
    locations:list[Location] = []
    try:
        con = sqlite3.connect(
            database_path, detect_types=sqlite3.PARSE_DECLTYPES | sqlite3.PARSE_COLNAMES
        )
        cur = con.cursor()
        long_ago = datetime.now(timezone.utc) - timedelta(days=30)
        # get all locations which don't have lat & lon
        # and have a country
        # and have not attempted geocoding in at since 'long_ago'
        cur.execute(
            """
            SELECT [Id], [City], [State], [Country]
            FROM Location
            WHERE ([Latitude] IS NULL 
                OR [Longitude] IS NULL)
                AND [Country] IS NOT NULL
                AND ([WhenAttemptedGeocode] IS NULL OR [WhenAttemptedGeocode] < ?)
            ORDER BY [Country] DESC, [State] DESC, [City] ASC
            """,
            (long_ago,),
        )
        rows:list[sqlite3.Row] = cur.fetchall()
        for row in rows:
            location = Location()
            location.id = row[0]
            location.city = row[1]
            location.state = row[2]
            location.country = row[3]
            #location.latitude = row[4]
            #location.longitude = row[5]
            #location.when_attempted_geocode = row[6]
            locations.append(location)
    except sqlite3.Error as error:
        print("Error while reading Locations from sqlite...", error)
    finally:
        if con:
            con.close()
    return locations

def update_latlon(database_path:str, location:Location) -> None:
    try:
        con = sqlite3.connect(
            database_path, detect_types=sqlite3.PARSE_DECLTYPES | sqlite3.PARSE_COLNAMES
        )
        cur = con.cursor()
        data = (
            location.latitude,
            location.longitude,
            location.geo,
            location.when_attempted_geocode,
            location.who_modified,
            location.last_modified,
            location.id,
        )
        cur.execute(
            "UPDATE Location SET Latitude = ?, Longitude = ?, Geo = ?, WhenAttemptedGeocode = ?, WhoModified = ?, LastModified = ? WHERE Id = ?",
            data,
        )
        con.commit()
    except sqlite3.Error as error:
        print("Error while updating Latitude and Longitude in sqlite...", error)
    finally:
        if con:
            con.close()

def update_geocode_attempt(database_path:str, location:Location) -> None:
    try:
        con = sqlite3.connect(
            database_path, detect_types=sqlite3.PARSE_DECLTYPES | sqlite3.PARSE_COLNAMES
        )
        cur = con.cursor()
        data = (
            location.when_attempted_geocode,
            location.who_modified,
            location.last_modified,
            location.id,
        )
        cur.execute(
            "UPDATE Location SET WhenAttemptedGeocode = ?, WhoModified = ?, LastModified = ? WHERE Id = ?",
            data,
        )
        con.commit()
    except sqlite3.Error as error:
        print("Error while updating Location geocode attempt date in sqlite...", error)
    finally:
        if con:
            con.close()

def populate_latlon(database_path:str, locations:list[Location]) -> None:
    """ Populate the Latitude and Longitude fields of the Location table by using Country, City, & State to geocode the address. 
    Use the geopy library to geocode the address via the Nominatim geocoder. """
    pass
    geolocator = Nominatim(user_agent="Palm Cold Hardiness 0.1")
    #location = geolocator.geocode("175 5th Avenue NYC")

    # read all the locations which don't already have lat & lon from the database
    current_index = 0
    for location in locations:
        current_index += 1
        print(f'Geocoding {current_index} of {len(locations)}')
        
        address = ''
        if location.city is not None:
            address += location.city
        if location.state is not None:
            if address != '':
                address += ', '
            address += location.state
        if location.country is not None:
            if address != '':
                address += ', '
            address += location.country
        print(f'  "{address}"')
   
        geocoded_location = None
        try:
            geocoded_location = geolocator.geocode(address)
        except Exception as e:
            print(f'  Error geocoding "{address}"', e)
        finally:
            location.when_attempted_geocode = datetime.now(timezone.utc)
            location.who_modified = 'Geocoder'
            location.last_modified = location.when_attempted_geocode 

        if geocoded_location is not None:
            location.latitude = geocoded_location.raw['lat']
            location.longitude = geocoded_location.raw['lon']
            location.geo = str(geocoded_location.raw)
            print(f'  {location.latitude}, {location.longitude}')
            update_latlon(database_path, location)
        else:
            print(f'  No location found.')
            update_geocode_attempt(database_path, location)

        # rate limit to avoid banning
        time.sleep(90) 



def populate_hrap(database_path:str):
    """ The US National Weather Service uses Hydrologic Rainfall Analysis Project (HRAP) grid to identify locations. 
    If a location is in the US, we can use the HRAP grid to consider rainfall data. """
    #if location.country.lower() != 'united states':
    #    continue
    pass