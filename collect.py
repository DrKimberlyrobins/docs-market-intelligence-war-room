import json, pathlib, datetime, urllib.request, urllib.parse, urllib.error, time, collections
BASE="https://api.elections.kalshi.com/trade-api/v2"
def get(path,params):
    for attempt in range(4):
        time.sleep(0.2)
        try:
            with urllib.request.urlopen(urllib.request.Request(BASE+path+"?"+urllib.parse.urlencode(params),headers={"User-Agent":"MarketResearch/1.0"}),timeout=15) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429 or attempt == 3: raise
            time.sleep(2**attempt)
p=pathlib.Path("data/snapshots.json")
previous={m["ticker"]:m for m in json.loads(p.read_text())["markets"]} if p.exists() else {}
markets=[]
errors=[]
series=get("/series",{"category":"Sports"}).get("series",[])
selected=[s for s in series if any(x in s.get("ticker","").upper() for x in ("NBA","NCAAB","NCAAW","NCAAMB","SOCCER","JLEAGUE","J1","EPL","UCL","MLS","LALIGA","BUNDESLIGA","SERIEA","LIGUE1")) and not any(x in s.get("ticker","").upper() for x in ("MVE","COMBO","SGP","NCAAMBACHAMP","NCAAMB2ML"))]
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
# Sample recent public trades for the 30 highest-volume markets.
end=int(time.time())
start=end-900
def volume(m):
    try: return float(m.get("volume_fp") or 0)
    except (TypeError,ValueError): return 0
for row in sorted(markets,key=volume,reverse=True)[:30]:
    try:
        trades={}
        cursor=""
        for page_no in range(5):
            args={"ticker":row["ticker"],"min_ts":start,"max_ts":end,"limit":1000}
            if cursor: args["cursor"]=cursor
            page=get("/markets/trades",args)
            for t in page.get("trades",[]):
                if t.get("trade_id"): trades[t["trade_id"]]=t
            cursor=page.get("cursor")
            if not cursor: break
        totals={"yes":0.0,"no":0.0,"unknown":0.0}
        patterns=collections.Counter()
        for t in trades.values():
            side=t.get("taker_side")
            qty=float(t.get("count_fp") or t.get("count") or 0)
            totals[side if side in ("yes","no") else "unknown"]+=qty
            patterns[(str(side),qty)]+=1
        row["trade_sample"]={"start":start,"end":end,"partial":bool(cursor),"totals":totals,"trade_count":len(trades),"largest_repeated_side_size_count":max(patterns.values(),default=0),"trades":list(trades.values())}
    except Exception as e:
        row["trade_error"]=str(e)
p.parent.mkdir(exist_ok=True)
p.write_text(json.dumps({"timestamp":datetime.datetime.now(datetime.timezone.utc).isoformat(),"markets":markets,"scan_truncated":bool(errors),"errors":errors,"series_count":len(selected)},indent=2))
print(len(markets), "markets;",len(selected),"series;",errors)
