"""Match workbook locations by normalized names, preserving reviewed display names."""
import csv
from pathlib import Path

from util.string import normalize_city, normalize_country, normalize_state

DATA = Path(__file__).parent


def location_key(city, state, country):
    def compact(value):
        return " ".join((value or "").split()) or None

    return (normalize_city(compact(city)), normalize_state(compact(state)),
            normalize_country(compact(country)))


def _place(row, prefix=""):
    place = tuple(row[prefix + field].strip() or None for field in ("city", "state", "country"))
    if not place[2]:
        raise ValueError("Missing country")
    return place


def _coordinate(row):
    place = _place(row)
    lat, lon = row["latitude"].strip(), row["longitude"].strip()
    if not (-90 <= float(lat) <= 90 and -180 <= float(lon) <= 180):
        raise ValueError("Invalid coordinates")
    return location_key(*place), (place, lat, lon)


def _alias(row):
    return location_key(*_place(row, "original_")), _place(row)


def _read(path, parse):
    rules = {}
    with path.open(encoding="utf-8-sig", newline="") as file:
        for number, row in enumerate(csv.DictReader(file), 2):
            try:
                key, value = parse(row)
                if key in rules:
                    raise ValueError(f"Duplicate location {key}")
                rules[key] = value
            except (AttributeError, KeyError, ValueError) as error:
                raise ValueError(f"{path.name} line {number}: {error}") from error
    return rules


def read_rules():
    aliases = _read(DATA / "location_aliases.csv", _alias)
    coordinates = _read(DATA / "location_coordinates.csv", _coordinate)
    return aliases, coordinates
