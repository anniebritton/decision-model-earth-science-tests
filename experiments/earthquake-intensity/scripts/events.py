"""The 14 earthquakes in this test and shared helpers.

Label key: the (year, month, day, epicenter lat, lon) that selects the main shock's rows in the intensity database (UTC).
Window: the newspaper dates streamed for the event (local dates, inclusive).
Magnitude: USGS ComCat preferred magnitude, queried 30 November 2026 (several events have none in the database).
Source: the database's data-source code for most of the event's rows.
"""
import io

import pandas as pd

EVENTS = [
    # id, label key, window, date as written for the model, magnitude, source
    ("1886-charleston", (1886, 9, 1, 32.90, -80.00), ("1886-08-31", "1886-09-30"), "August 31, 1886", 7.03, "B"),
    ("1906-san-francisco", (1906, 4, 18, 38.00, -123.00), ("1906-04-18", "1906-05-18"), "April 18, 1906", 7.9, "S"),
    ("1915-pleasant-valley", (1915, 10, 3, 40.50, -117.50), ("1915-10-02", "1915-11-02"), "October 2, 1915", 6.8, "W"),
    ("1916-north-carolina", (1916, 2, 21, 35.50, -82.50), ("1916-02-20", "1916-03-22"), "February 21, 1916", 5.2, "W"),
    ("1916-alabama", (1916, 10, 18, 33.50, -86.20), ("1916-10-17", "1916-11-17"), "October 18, 1916", 5.1, "W"),
    ("1917-missouri", (1917, 4, 9, 38.10, -90.60), ("1917-04-08", "1917-05-09"), "April 9, 1917", 5.1, "W"),
    ("1918-san-jacinto", (1918, 4, 21, 33.75, -117.00), ("1918-04-20", "1918-05-21"), "April 21, 1918", 6.7, "W"),
    ("1925-charlevoix", (1925, 3, 1, 48.25, -70.75), ("1925-02-28", "1925-03-30"), "February 28, 1925", 6.3, "C"),
    ("1925-montana", (1925, 6, 28, 46.00, -111.20), ("1925-06-27", "1925-07-28"), "June 27, 1925", 6.6, "C"),
    ("1929-grand-banks", (1929, 11, 18, 44.00, -56.00), ("1929-11-18", "1929-12-18"), "November 18, 1929", 7.2, "U"),
    ("1933-long-beach", (1933, 3, 11, 33.58, -117.98), ("1933-03-10", "1933-04-09"), "March 10, 1933", 6.4, "U"),
    ("1935-timiskaming", (1935, 11, 1, 46.78, -79.06), ("1935-11-01", "1935-12-01"), "November 1, 1935", 6.17, "U"),
    ("1944-cornwall-massena", (1944, 9, 5, 44.75, -74.75), ("1944-09-05", "1944-10-05"), "September 5, 1944", 5.74, "U"),
    ("1959-hebgen-lake", (1959, 8, 18, 44.83, -111.08), ("1959-08-17", "1959-09-16"), "August 17, 1959", 7.2, "U"),
]
# Labels for 1886 and 1906 were compiled partly from newspaper accounts (B: Bollinger and Stover 1976, from Dutton 1889;
# S: Scott 1965, from the Lawson commission report). The rest come from observer and questionnaire reports
# (W: Weather Bureau 1914-24; C: Coast and Geodetic Survey quarterly reports 1925-27; U: United States Earthquakes).
NEWSPAPER_SOURCES = {"B", "S"}

COLUMNS = ["year", "month", "day", "h", "mi", "s", "utc", "ug", "lat", "lon", "mag", "depth", "dist", "clat", "clon",
           "mmi", "state", "city", "src", "country"]


def labels():
    """The intensity database as a DataFrame (data/eqint.tab, from fetch_labels.py)."""
    txt = open("data/eqint.tab").read().split("*/\n", 1)[1]
    d = pd.read_csv(io.StringIO(txt), sep="\t")
    d.columns = COLUMNS
    return d


def event_rows(lab, key):
    y, m, d, la, lo = key
    return (lab.year == y) & (lab.month == m) & (lab.day == d) & (lab.lat == la) & (lab.lon == lo)
