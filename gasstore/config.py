"""Settings in one place: data sources, cities and their weights, model choices."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RAW = DATA / "raw"
OUTPUT = ROOT / "output"

# --- EIA weekly storage -----------------------------------------------------
# Lower 48 working gas in underground storage, Bcf, weeks ending Friday.
# The weekly report comes out Thursday 10:30 ET for the week ending the Friday before.
SERIES_ID = "NW2_EPG0_SWO_R48_BCF"
XLS_URL = "https://www.eia.gov/dnav/ng/hist_xls/NW2_EPG0_SWO_R48_BCFw.xls"
API_URL = "https://api.eia.gov/v2/natural-gas/stor/wkly/data/"
# Optional: a free EIA API key (https://www.eia.gov/opendata/register.php) is used
# only if the Excel download fails. Put it in a file called eia_key.txt in the
# project folder, or in the EIA_API_KEY environment variable.

# --- Weather ----------------------------------------------------------------
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_PAUSE = 8.0  # seconds between long archive downloads (stays under the free per-minute limit)
BASE_F = 65.0  # degree days are measured from 65 °F, the US industry convention

# (lat, lon, heating weight, cooling weight)
# Heating weights lean toward the cold, gas-heated North-East and Midwest, where
# winter withdrawals come from. Cooling weights lean toward Texas, the South and
# California, where summer air-conditioning load is met by gas-fired power plants.
# These are rough hand-set weights, not official ones: a trading desk would use
# gas-customer or population weights. Changing them is a good experiment.
CITIES = {
    "Chicago":      (41.88, -87.63, 0.13, 0.06),
    "New York":     (40.71, -74.01, 0.13, 0.09),
    "Boston":       (42.36, -71.06, 0.05, 0.02),
    "Philadelphia": (39.95, -75.17, 0.06, 0.04),
    "Washington":   (38.91, -77.04, 0.05, 0.05),
    "Pittsburgh":   (40.44, -79.99, 0.05, 0.02),
    "Detroit":      (42.33, -83.05, 0.08, 0.03),
    "Columbus":     (39.96, -83.00, 0.05, 0.02),
    "Minneapolis":  (44.98, -93.27, 0.06, 0.02),
    "Kansas City":  (39.10, -94.58, 0.04, 0.03),
    "Denver":       (39.74, -104.99, 0.04, 0.02),
    "Atlanta":      (33.75, -84.39, 0.05, 0.08),
    "Dallas":       (32.78, -96.80, 0.06, 0.14),
    "Houston":      (29.76, -95.37, 0.04, 0.14),
    "Phoenix":      (33.45, -112.07, 0.01, 0.07),
    "Los Angeles":  (34.05, -118.24, 0.06, 0.08),
    "Miami":        (25.76, -80.19, 0.00, 0.09),
    # Added for the regional model (zero hand weights, so the original series is unchanged).
    "Nashville":      (36.16, -86.78, 0.0, 0.0),
    "Seattle":        (47.61, -122.33, 0.0, 0.0),
    "San Francisco":  (37.77, -122.42, 0.0, 0.0),
    "Salt Lake City": (40.76, -111.89, 0.0, 0.0),
}

# --- Data-based weights and EIA storage regions -------------------------------
# EIA's five weekly storage regions (https://ir.eia.gov/ngs/notes.html) and the
# EIA series for each region's working gas in storage.
REGIONS = {
    "East": ("R31", ["CT", "DE", "DC", "FL", "GA", "MA", "MD", "ME", "NH", "NJ", "NY", "NC", "OH",
                     "PA", "RI", "SC", "VT", "VA", "WV"]),
    "Midwest": ("R32", ["IL", "IN", "IA", "KY", "MI", "MN", "MO", "TN", "WI"]),
    "South Central": ("R33", ["AL", "AR", "KS", "LA", "MS", "OK", "TX"]),
    "Mountain": ("R34", ["AZ", "CO", "ID", "MT", "NE", "NM", "NV", "ND", "SD", "UT", "WY"]),
    "Pacific": ("R35", ["CA", "OR", "WA"]),
}
REGION_XLS = "https://www.eia.gov/dnav/ng/hist_xls/NW2_EPG0_SWO_{code}_BCFw.xls"
# EIA's history web pages; in late 2026 the .xls files above stopped updating in May.
REGION_HTM = "https://www.eia.gov/dnav/ng/hist/nw2_epg0_swo_{code}_bcfw.htm"

# Each state's weather comes from the nearest city (or a split between two). Hand-set.
STATE_CITY = {
    "CT": {"Boston": 1}, "DE": {"Philadelphia": 1}, "DC": {"Washington": 1}, "FL": {"Miami": 1},
    "GA": {"Atlanta": 1}, "MA": {"Boston": 1}, "MD": {"Washington": 1}, "ME": {"Boston": 1},
    "NH": {"Boston": 1}, "NJ": {"New York": 1}, "NY": {"New York": 1}, "NC": {"Atlanta": .5, "Washington": .5},
    "OH": {"Columbus": 1}, "PA": {"Philadelphia": .5, "Pittsburgh": .5}, "RI": {"Boston": 1},
    "SC": {"Atlanta": 1}, "VT": {"Boston": 1}, "VA": {"Washington": 1}, "WV": {"Pittsburgh": 1},
    "IL": {"Chicago": 1}, "IN": {"Chicago": .5, "Columbus": .5}, "IA": {"Minneapolis": .5, "Kansas City": .5},
    "KY": {"Nashville": 1}, "MI": {"Detroit": 1}, "MN": {"Minneapolis": 1}, "MO": {"Kansas City": 1},
    "TN": {"Nashville": 1}, "WI": {"Chicago": .7, "Minneapolis": .3},
    "AL": {"Atlanta": 1}, "AR": {"Dallas": .5, "Nashville": .5}, "KS": {"Kansas City": 1},
    "LA": {"Houston": 1}, "MS": {"Houston": .5, "Atlanta": .5}, "OK": {"Dallas": .6, "Kansas City": .4},
    "TX": {"Dallas": .5, "Houston": .5},
    "AZ": {"Phoenix": 1}, "CO": {"Denver": 1}, "ID": {"Salt Lake City": 1}, "MT": {"Denver": 1},
    "NE": {"Kansas City": 1}, "NM": {"Phoenix": .5, "Denver": .5}, "NV": {"Phoenix": .7, "Salt Lake City": .3},
    "ND": {"Minneapolis": 1}, "SD": {"Minneapolis": 1}, "UT": {"Salt Lake City": 1}, "WY": {"Denver": 1},
    "CA": {"Los Angeles": .6, "San Francisco": .4}, "OR": {"Seattle": 1}, "WA": {"Seattle": 1},
}

# Heating weight = residential natural gas customers, 2024 (EIA, Number of Natural Gas
# Consumers, residential). Cooling weight = gas delivered to power plants, 2024, MMcf
# (EIA, Natural Gas Delivered to Electric Power Consumers): hot weeks burn gas for power.
# Note: one recent year is used for every year tested; state shares change slowly.
RESIDENTIAL_CUSTOMERS = {
    "AL": 799428, "AZ": 1395584, "AR": 568727, "CA": 11428636, "CO": 1937980, "CT": 597512, "DE": 203443,
    "DC": 153561, "FL": 945906, "GA": 1915244, "ID": 475518, "IL": 4002563, "IN": 1866080, "IA": 969793,
    "KS": 892739, "KY": 795860, "LA": 927737, "ME": 42989, "MD": 1210355, "MA": 1604279, "MI": 3441467,
    "MN": 1663597, "MS": 425053, "MO": 1461770, "MT": 295415, "NE": 560551, "NV": 966710, "NH": 116692,
    "NJ": 2839369, "NM": 619406, "NY": 4617162, "NC": 1444353, "ND": 158611, "OH": 3501459, "OK": 989595,
    "OR": 809918, "PA": 2895337, "RI": 253412, "SC": 837026, "SD": 212508, "TN": 1252232, "TX": 5308705,
    "UT": 1102955, "VT": 49358, "VA": 1303910, "WA": 1287447, "WV": 336511, "WI": 1887729, "WY": 174634,
}
POWER_BURN_MMCF = {
    "AL": 459107, "AZ": 419141, "AR": 184459, "CA": 566863, "CO": 141984, "CT": 174768, "DE": 27465,
    "DC": 0, "FL": 1454448, "GA": 404513, "ID": 52957, "IL": 208972, "IN": 288446, "IA": 62210,
    "KS": 51272, "KY": 140072, "LA": 403842, "ME": 42652, "MD": 103050, "MA": 118112, "MI": 425731,
    "MN": 113877, "MS": 433118, "MO": 84220, "MT": 9933, "NE": 13742, "NV": 182674, "NH": 31758,
    "NJ": 223864, "NM": 99797, "NY": 509646, "NC": 430803, "ND": 25139, "OH": 594647, "OK": 381489,
    "OR": 174445, "PA": 996166, "RI": 64922, "SC": 176210, "SD": 18669, "TN": 117490, "TX": 2121502,
    "UT": 87117, "VT": 8, "VA": 436811, "WA": 122986, "WV": 31242, "WI": 188769, "WY": 48600,
}

# Monthly US supply and exports (EIA, million cubic feet per month). EIA publishes these
# about three months late, so a week only uses the month SUPPLY_LAG_MONTHS earlier.
SUPPLY_SERIES = {
    "lng_exports": "https://www.eia.gov/dnav/ng/hist_xls/N9133US2m.xls",
    "dry_production": "https://www.eia.gov/dnav/ng/hist_xls/N9070US2m.xls",
    "mexico_exports": "https://www.eia.gov/dnav/ng/hist_xls/N9132MX2m.xls",
}
SUPPLY_LAG_MONTHS = 3


def city_weights(states=None) -> dict:
    """{city: (heating weight, cooling weight)} from customer and power-burn data,
    for the given states (all states in the five regions by default), summing to 1."""
    states = states or [s for _, ss in REGIONS.values() for s in ss]
    h, c = {}, {}
    for s in states:
        for city, share in STATE_CITY[s].items():
            h[city] = h.get(city, 0) + RESIDENTIAL_CUSTOMERS[s] * share
            c[city] = c.get(city, 0) + POWER_BURN_MMCF[s] * share
    th, tc = sum(h.values()), sum(c.values())
    return {k: (h[k] / th, c[k] / tc) for k in h}

# --- Analysis ---------------------------------------------------------------
STORAGE_START = "2010-01-01"   # first week of the current EIA weekly series
WEATHER_START = "2000-01-01"   # earlier, so weather "normals" exist from 2010
NORMAL_YEARS = 10              # weather normal = average of the previous 10 years
TEST_START = "2018-01-01"      # walk-forward evaluation starts here
HOLDOUT_START = "2022-01-01"   # model choices were made on 2018-2021 only; 2022 on is the untouched test
DRIFT_YEARS = 3                # the weather-adjusted model only learns from recent years
# EIA's announced exceptions to the Thursday 10:30 a.m. ET release (https://ir.eia.gov/ngs/schedule.html),
# keyed by the storage week they report. Check that page each autumn and add the new dates.
ALT_RELEASE = {
    "2025-11-07": "2025-11-14 10:30", "2025-11-21": "2025-11-26 12:00", "2025-12-19": "2025-12-29 12:00",
    "2025-12-26": "2025-12-31 12:00", "2026-11-06": "2026-11-13 10:30", "2026-11-20": "2026-11-25 12:00",
    "2026-12-18": "2026-12-23 12:00", "2027-11-05": "2027-11-10 12:00", "2027-11-19": "2027-11-24 12:00",
}

INTERVAL = 0.80                # prediction interval coverage target
INTERVAL_YEARS = 3             # ranges use the model's errors in the same season over this many years
INTERVAL_SCALE = 1.0           # no extra widening: centred ranges hit 82% (2018-21) and 83% (2022+)
RANDOM_SEED = 0
