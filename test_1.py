import json
import requests

# BLS API address
url = "https://api.bls.gov/publicAPI/v2/timeseries/data/"


payload = {
    "seriesid": ["CES0000000001"],
    "startyear": "2020",
    "endyear": "2026",
    "registrationkey": "c3c9676242f54cfd9848a89cb799e5bd" #API KEY
}

response = requests.post(url, json=payload)
data = response.json()
print(data["status"])
print(json.dumps(data, indent =2)[:200])

