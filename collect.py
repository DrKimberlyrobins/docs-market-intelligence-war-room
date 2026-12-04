import json, pathlib, datetime, urllib.request, urllib.parse
BASE="https://api.elections.kalshi.com/trade-api/v2"
def get(path,params):
    with urllib.request.urlopen(urllib.request.Request(BASE+path+"?"+urllib.parse.urlencode(params),headers={"User-Agent":"MarketResearch/1.0"}),timeout=30) as r: return json.load(r)
p=pathlib.Path("data/snapshots.json")
previous={m["ticker"]:m for m in json.loads(p.read_text())["markets"]} if p.exists() else {}
markets=[]
errors=[]
series=get("/series",{"category":"Sports"}).get("series",[])
selected=[s for s in series if any(x in s.get("ticker","").upper() for x in ("NBA","NCAAB","NCAAW","SOCCER","JLEAGUE","J1","EPL","UCL","MLS","LALIGA","BUNDESLIGA","SERIEA","LIGUE1")) and not any(x in s.get("ticker","").upper() for x in ("MVE","COMBO"))]
for s in selected:
    cursor=""
    try:
        for i in range(10):
            args={"series_ticker":s["ticker"],"status":"open","limit":1000}
            if cursor: args["cursor"]=cursor
            page=get("/markets",args)
            for m in page.get("markets",[]):
                ticker=m["ticker"]
                if "MVE" in ticker or m.get("mve_selected_legs"): continue
                try:
                    if not 0<float(m.get("yes_ask_dollars") or 0)<=1: continue
                except ValueError: continue
                row={k:m.get(k) for k in ("ticker","event_ticker","title","yes_bid_dollars","yes_ask_dollars","volume_fp","expected_expiration_time")}
                row["series"]=s["ticker"]
                try: row["change"]=round(float(row["yes_ask_dollars"])-float(previous[ticker]["yes_ask_dollars"]),4)
                except (KeyError,TypeError,ValueError): row["change"]=None
                markets.append(row)
            cursor=page.get("cursor")
            if not cursor: break
        if cursor: errors.append(s["ticker"]+": truncated")
    except Exception as e: errors.append(s["ticker"]+": "+str(e))
if not selected or (not markets and errors): raise RuntimeError(str(errors) or "No matching series")
p.parent.mkdir(exist_ok=True)
p.write_text(json.dumps({"timestamp":datetime.datetime.now(datetime.timezone.utc).isoformat(),"markets":markets,"scan_truncated":bool(errors),"errors":errors,"series_count":len(selected)},indent=2))
print(len(markets), "markets;",len(selected),"series;",errors)
