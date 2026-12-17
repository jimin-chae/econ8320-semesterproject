
#fetch data from bls


import json
import os
from datetime import date
from pathlib import Path

import pandas as pd
import requests

from series_config import (SERIES, START_YEAR, BASE_MONTH,REAL_WAGE_ID, REAL_WAGE_META, NOMINAL_WAGE_ID, CPI_ALL_ID)

URL = "https://api.bls.gov/publicAPI/v2/timeseries/data/"
DATA_DIR = Path(__file__).parent / "data"


def get_key():
    """Read the BLS key, ignoring spaces, line breaks or quotes pasted with it."""
    key = os.environ.get("BLS_API_KEY", "").strip().strip("\"'").strip()
    if not key:
        raise SystemExit("BLS_API_KEY is empty. Add it under GitHub repo Settings > "
                         "Secrets and variables > Actions.")
    return key


def get_data():
    key = get_key()
    payload = {
        "seriesid": list(SERIES),
        "startyear": str(START_YEAR),
        "endyear": str(date.today().year),
        "registrationkey": key,
    }
    response = requests.post(URL, json=payload, timeout=60)
    data = response.json()

    for msg in data["message"]:
        print("BLS:", msg)

    if any("key" in msg.lower() and "invalid" in msg.lower() for msg in data["message"]):
        raise SystemExit("BLS rejected the API key. Check that it is activated and not expired, "
                         "then update the BLS_API_KEY secret in GitHub.")

    # preventing CSV overwritten
    if data["status"] != "REQUEST_SUCCEEDED":
        raise RuntimeError("BLS request failed: " + data["status"])
    return data


# to table
def to_table(data):
    rows = []
    for s in data["Results"]["series"]:
        for obs in s["data"]:
            if obs["period"] == "M13": # annual average excluded
                continue
            notes = [f["text"] for f in obs["footnotes"] if f.get("text")]
            rows.append({
                "date": pd.Timestamp(int(obs["year"]), int(obs["period"][1:]), 1),
                "series_id": s["seriesID"],
                "value": pd.to_numeric(obs["value"], errors="coerce"),  # "-" -> NaN
                "footnote": "; ".join(notes),
            })
    return pd.DataFrame(rows)


def fill_missing_months(df):
    """Make sure every series has a row for every month, even ones BLS skipped.
    Without this, comparing with 12 rows earlier would not always be 12 months earlier."""
    filled = []
    for sid, g in df.groupby("series_id"):
        g = g.set_index("date").sort_index()
        all_months = pd.date_range(g.index.min(), g.index.max(), freq="MS")
        g = g.reindex(all_months)
        g["series_id"] = sid
        g["footnote"] = g["footnote"].fillna("")
        filled.append(g.rename_axis("date").reset_index())
    return pd.concat(filled, ignore_index=True)


def add_real_wage(df):
    """Real wage = food-service hourly earnings / CPI all items, in Feb 2020 dollars."""
    wage = df[df.series_id == NOMINAL_WAGE_ID].set_index("date")["value"]
    cpi = df[df.series_id == CPI_ALL_ID].set_index("date")["value"]
    cpi_base = cpi[pd.Timestamp(BASE_MONTH)]

    real = (wage / cpi * cpi_base).round(2)
    real_df = pd.DataFrame({"date": real.index, "series_id": REAL_WAGE_ID,
                            "value": real.values, "footnote": ""})
    return pd.concat([df, real_df], ignore_index=True)


def add_calculations(df):
    """Add names and the calculated columns for each series."""
    info = dict(SERIES)
    info[REAL_WAGE_ID] = REAL_WAGE_META
    base = pd.Timestamp(BASE_MONTH)

    out = []
    for sid, g in df.groupby("series_id"):
        g = g.sort_values("date").copy()
        g["name"] = info[sid]["name"]
        g["stage"] = info[sid]["stage"]

        v = g["value"]
        g["change"] = v - v.shift(1)                   # 
        g["yoy_pct"] = (v / v.shift(12) - 1) * 100     # yoy
        base_value = g.loc[g.date == base, "value"].iloc[0]
        g["index_base"] = v / base_value * 100
        out.append(g)

    df = pd.concat(out, ignore_index=True)
    df[["change", "yoy_pct", "index_base"]] = df[["change", "yoy_pct", "index_base"]].round(3)
    columns = ["date", "series_id", "name", "stage", "value",
               "change", "yoy_pct", "index_base", "footnote"]
    return df[columns].sort_values(["series_id", "date"])


def save(df):
    DATA_DIR.mkdir(exist_ok=True)
    df.to_csv(DATA_DIR / "labor_data.csv", index=False, date_format="%Y-%m-%d")

    latest = df.dropna(subset=["value"]).groupby("series_id")["date"].max()
    latest = latest.dt.strftime("%Y-%m").to_dict()
    with open(DATA_DIR / "metadata.json", "w") as f:
        json.dump({"latest_month": latest}, f, indent=2, sort_keys=True)

    print(f"Saved {len(df)} rows for {df.series_id.nunique()} series")


if __name__ == "__main__":
    data = get_data()
    df = to_table(data)
    df = fill_missing_months(df)
    df = add_real_wage(df)
    df = add_calculations(df)
    save(df)