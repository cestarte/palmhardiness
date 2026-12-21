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

Run `python prepare_database.py` for a fresh database. For a map with existing coordinates, start instead by copying the bundled `palmhardiness.db` to the new path and running `python prepare_database.py --drop` on **that copy**. This refreshes the schema and keeps the location cache.

## 3. Perform the import

Use the downloaded workbook's actual path, including any duplicate-file suffix.

```sh
python populate_database.py --excel "$HOME/Downloads/20261206_ColdHardinessMasterData.xlsx"
```

The December 6, 2026 workbook should yield 6,463 palm observations, 315 cycad observations and 118 events. One palm report has an unknown country and remains available on the plant page.

### Location

The excel import populates the Location table with any new places which don't already exist in the location table. Next we need to run a *geocode* process to gather a lat/lon coord for those places. **Populating the location table with coords is a slow process.** We're using the free Nominatim geocoding service and we don't want to spam them. For that reason, each geocode request is followed by 90 seconds of sleep time before the next request is made. (You can run the app without this, but only places with coordinates will appear on the map.)

> If you used the included database, you already have most/all locations geocoded.

`python ./populate_database.py --location`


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