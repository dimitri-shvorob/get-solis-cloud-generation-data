import base64
import datetime
import hashlib
import hmac
import json
from pathlib import Path

import pandas as pd
import polars as pl
import requests

PATH = Path(r"C:\Users\dimit\Documents\GitHub\get-solis-cloud-generation-data")

with Path.open(PATH / "secrets.json") as d:
    secrets = json.load(d)

URL = "https://www.soliscloud.com:13333/v1/api/inverterDay"
URI = "/v1/api/inverterDay"

dates = pl.date_range(
    start = datetime.date(2025, 7, 7),
    end = datetime.date.today() - datetime.timedelta(days=1), eager=True
)

for date in dates:
    date_str_iso = date.isoformat()
    print(date)

    body = f'{{"sn": "{secrets["sn"]}","money":"GBP","time":"{date_str_iso}","timeZone":0}}'
    md5 = hashlib.md5(body.encode()).hexdigest()
    date_str = datetime.datetime.now(datetime.timezone.utc).strftime(
        "%a, %d %b %Y %H:%M:%S GMT"
    )
    string = f"POST\n{md5}\napplication/json\n{date_str}\n{URI}"
    sig = base64.b64encode(
        hmac.new(secrets["key_secret"].encode(), string.encode(), hashlib.sha1).digest()
    ).decode()

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"API {secrets['key_id']}:{sig}",
        "Content-MD5": md5,
        "Date": date_str,
    }

    r = requests.post(URL, headers=headers, data=body, timeout=10)
    data = r.json()["data"]
    if len(data) > 0:
        df = pl.DataFrame(data).select("timeStr", "eToday", "eTotal")
        df.write_parquet(PATH / "data" / f"{date_str_iso}.parquet")
    else:
        print(f"No data for {date_str_iso}")

