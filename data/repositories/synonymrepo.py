import openpyxl
import sqlite3
from util.string import clean
from data.models.synonym import Synonym
from data.queries.synonymqueries import queries

def read_from_excel(workbook:str, sheet:str) -> list[Synonym]:
    items:list[Synonym] = []
    print("Reading synonyms from spreadsheet...", sheet)
    wb = openpyxl.load_workbook(workbook, read_only=True)
    ws = wb[sheet]

    rows = ws.values
    headers = next(rows)
    for values in rows:
        row = dict(zip(headers, values))
        for key in ("Palm ID", "Palm ID 2"):
            if row.get(key) is None:
                continue
            item = Synonym()
            item.palm_legacy_id = int(row[key])
            item.genus = clean(row["Genus"])
            item.species = clean(row["Species"])
            item.variety = clean(row["Variety"])
            items.append(item)

    wb.close()
    return items

def write_to_database(database_path:str, synonyms:list[Synonym]) -> None:
    print("Inserting synonyms to database...")
    try:
        con = sqlite3.connect(
            database_path, detect_types=sqlite3.PARSE_DECLTYPES | sqlite3.PARSE_COLNAMES
        )
        cur = con.cursor()

        for item in synonyms:
            data = (
                item.id,
                item.palm_legacy_id,
                item.genus,
                item.species,
                item.variety,
                item.last_modified.isoformat(sep=" "),
                item.who_modified,
            )
            cur.execute(
                queries['insert'],
                data,
            )
        con.commit()
    finally:
        if con:
            con.close()

