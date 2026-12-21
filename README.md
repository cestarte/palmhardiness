# Palm Hardiness

[New to Palm Hardiness? Take a short tour of the app and learn how to read the reports.](docs/README.md)

Palm enthusiasts the world over are sharing their observations online in forums. The information is out there but it's scattered across various forum threads and sites. A large effort has been made to collect and organize this data, and the goal of this app is to provide an easy way to browse it.

> Thanks to all the contributors and especially to [kinzyjr](https://www.palmtalk.org/forum/profile/5832-kinzyjr/ ) who aggregated all the data this app is built to display.
> kinzyjr provides it as an annual Excel document in the [cold hardiness master data](https://www.palmtalk.org/forum/topic/61358-0000-cold-hardiness-observation-master-data/ ) thread on [PalmTalk](https://www.palmtalk.org). The importer has been tested with the December 6, 2026 workbook.

For now, the app is hosted at https://palmcoldhardiness.azurewebsites.net/

See [Screenshots](#screenshots)

## Prerequisites
  * [Python](https://www.python.org) 3 (Developed against 3.11.)
    * Ability to install python modules through `pip`

# Quick Start

From the repository root on macOS or Linux, use a new local database so the bundled copy stays intact. Set the workbook path to match your download. See [setup](setup.md) for Windows, map coordinates and reimports.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export PALMHARDINESS_DB="$PWD/.venv/local.db"
python prepare_database.py
python populate_database.py --excel "$HOME/Downloads/20261206_ColdHardinessMasterData.xlsx"
python -m flask --app app run --port 5050
```

Open [Palm Hardiness](http://127.0.0.1:5050/). Search for **Acanthophoenix crinita** and open the plant. The December workbook includes five observations, including a 24°F report from Leu Gardens in February 2026.

# Libraries

Styling is the default bulma 1.0

  * https://bulma.io/documentation/

Icons are provided by Font Awesome 6 (free)

  * https://fontawesome.com/download

Geocoding is provided by Nominatim

  * https://operations.osmfoundation.org/policies/nominatim/

# Screenshots

![Palm Index](./static/readme/palm_index.png)
![Palm Detail](./static/readme/palm_detail.png)
![Map](./static/readme/map.png)