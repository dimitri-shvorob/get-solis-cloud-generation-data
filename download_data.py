import base64
import datetime
import hashlib
import hmac
import json
from pathlib import Path

import polars as pl
import requests

try:
    PROJECT_DIR = Path(__file__).resolve().parent
except NameError:
    # __file__ is unavailable when code is entered directly into a REPL
    PROJECT_DIR = Path.cwd()

with Path.open(PROJECT_DIR / "secrets.json") as d:
    secrets = json.load(d)

URL = "https://www.soliscloud.com:13333/v1/api/inverterDay"
URI = "/v1/api/inverterDay"

dates = pl.date_range(
    start=datetime.date(2026, 5, 16),
    end=datetime.date.today() - datetime.timedelta(days=1),
    eager=True,
)

for date in dates:
    date_str_iso = date.isoformat()
    print(date)

    payload = {
        "sn": secrets["sn"],
        "money": "GBP",
        "time": date_str_iso,
        "timeZone": 0,
    }

    body = json.dumps(payload, separators=(",", ":"))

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
        df.write_parquet(PROJECT_DIR / "data" / f"{date_str_iso}.parquet")
    else:
        print(f"No data for {date_str_iso}")
