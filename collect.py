import json, pathlib, datetime, urllib.request, urllib.parse
BASE = "https://api.elections.kalshi.com/trade-api/v2"
def get(path, params):
    url = BASE + path + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent":"MarketResearch/1.0"}), timeout=30) as r:
        return json.load(r)
p = pathlib.Path("data/snapshots.json")
previous = {}
if p.exists():
    previous = {m["ticker"]:m for m in json.loads(p.read_text())["markets"]}
markets = []
cursor = ""
for _ in range(20):
    args = {"limit":1000,"status":"open"}
    if cursor: args["cursor"] = cursor
    page = get("/markets",args)
    for m in page.get("markets",[]):
        title = m.get("title","")
        ticker = m.get("ticker","")
        if not any(x in ticker.upper() for x in ("NBA","NCAAB","NCAAW","SOCCER","JLEAGUE","EPL","UCL","MLS")): continue
        old = previous.get(ticker,{})
        row = {k:m.get(k) for k in ("ticker","title","yes_bid_dollars","yes_ask_dollars","volume_fp")}
        try: row["change"] = round(float(row["yes_ask_dollars"])-float(old["yes_ask_dollars"]),4)
        except (KeyError,TypeError,ValueError): row["change"] = None
        markets.append(row)
    cursor = page.get("cursor")
    if not cursor: break
stamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
p.parent.mkdir(exist_ok=True)
p.write_text(json.dumps({"timestamp":stamp,"markets":markets,"scan_truncated":bool(cursor)},indent=2))
print("Markets collected:",len(markets),"Scan truncated:",bool(cursor))
