import json
import os
import requests
from series_config import SERIES

url = "https://api.bls.gov/publicAPI/v2/timeseries/data/"
key = os.environ.get("BLS_API_KEY")

payload = {
    "seriesid": list(SERIES),
    "startyear": "2020",
    "endyear": "2026",
    "registrationkey": "c3c9676242f54cfd9848a89cb799e5bd",
}

response = requests.post(url, json=payload)
data = response.json()

print(data["status"])
print(data["message"])

# how many months each series has
for s in data["Results"]["series"]:
    print(s["seriesID"], len(s["data"]))

# look at one observation
print(data["Results"]["series"][0]["data"][0])

# check unemployment for October 2025
for s in data["Results"]["series"]:
    if s["seriesID"] == "LNS14000000":
        for obs in s["data"]:
            if obs["year"] == "2025" and obs["period"] == "M10":
                print(obs)

# save it so I don't have to call the API every time
with open("sample_response.json", "w") as f:
    json.dump(data, f)