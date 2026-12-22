# Setup

The following commands will walk you through setting up the environment, preparing a database, and running the app.

Or return to the [README](README.md)

## 1. Virtual Environment

Create an environment to prevent cluttering up your default install. This is only necessary once. (But it is safe to delete the directory it creates and re-run the command as often as you please.)

`python -m venv venv`

Now initialize the environment. Do this every time before running the app. 

### macOS and linux

`source ./venv/bin/activate`

### Windows

From a powershell terminal:

`venv\Scripts\Activate.ps1`

### 1a. Install the prerequisites

Packages required by the python app are listed in the text file.

`pip install -r requirements.txt`

![Prepare the environment](./static/readme/environment.png)

## 2. Create the sqlite database

Use a new file in the virtual environment. The app and both scripts use `PALMHARDINESS_DB` in the current terminal. Set it again when opening a new terminal. Without it they use `palmhardiness.db` in the working directory.

On macOS or Linux use `export PALMHARDINESS_DB="$PWD/venv/local.db"`. In PowerShell use `$env:PALMHARDINESS_DB = "$PWD/venv/local.db"`.

Run `python prepare_database.py` to create the tables. The workbook import loads saved coordinates automatically, even with an empty database.

## 3. Perform the import

Use the downloaded workbook's actual path, including any duplicate-file suffix.

```sh
python populate_database.py --excel "$HOME/Downloads/20261206_ColdHardinessMasterData.xlsx"
```

### Location

The importer keeps the workbook's city, state and country on each report and event. It links those records to the corrected location for display and mapping. The rules use names, so reordering the workbook or rebuilding the database does not change which correction applies.

- [location_aliases.csv](data/location_aliases.csv) maps the original city, state and country to their corrected values. All three fields must match after normalization, including blank fields. Matching ignores case and extra whitespace. For example, a report from San Diego, FL links to San Diego, CA. Enter the final destination directly because aliases apply once.
- [location_coordinates.csv](data/location_coordinates.csv) stores the display names, decimal coordinates, source and notes. Use negative values for west and south. These coordinates take precedence over previously cached values. Regional approximations are marked in the source column.

After an import, review the list of places missing coordinates. To look up eligible places, run `python populate_database.py --location`. This optional step contacts Nominatim, waits 90 seconds between requests and skips attempts made within the last 30 days. Check the returned places before copying approved coordinates into the CSV for future imports. The command updates only the database.

Save both files as UTF-8 CSVs. After editing them, import into a fresh database to check the results. Locations sourced from Nominatim use map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright).

## 4. Launch the web app

This launches a development Flask server, probably running at http://localhost:5000 (check your terminal.) Access the app by opening a web browser to the URL.

> Safari users: You might need to replace `localhost` with `127.0.0.1`. Ex: http://127.0.0.1:5000


`python app.py`

![Launch the app](./static/readme/launch.png)



# Drop the database for reimport 

The prepare script has a `--drop` argument which will first delete any existing database tables before creating them. 

`python prepare_database.py --drop`

## Drop Location 

There is a special table named `Location` which is not dropped with the `--drop` argument. It's better to keep this table populated. [Read more about Location](#location) If for some reason you need to destroy the contents of this table, see the arguments of `prepare_database.py`.

----

Return to the [README](README.md)