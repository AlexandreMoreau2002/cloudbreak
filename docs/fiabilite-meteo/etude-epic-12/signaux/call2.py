import httpx, json
locs=[("moucherotte",45.147603,5.639453),("grenoble_vallee",45.19,5.72)]
hourly=["cloud_cover_low","cloud_cover_mid","sunshine_duration","shortwave_radiation","visibility","relative_humidity_2m","temperature_2m","relative_humidity_925hPa","relative_humidity_1000hPa","temperature_925hPa","temperature_850hPa"]
p={"latitude":"45.147603,45.19","longitude":"5.639453,5.72","hourly":",".join(hourly),"models":"icon_d2_eps,icon_eu_eps,ecmwf_ifs025","forecast_days":7,"timezone":"Europe/Paris"}
r=httpx.get("https://ensemble-api.open-meteo.com/v1/ensemble",params=p,timeout=90)
print(r.status_code,len(r.content),r.text[:300] if r.status_code!=200 else '')
if r.status_code==200: open("/private/tmp/claude-501/s/588760693778/scratchpad/epic12/signaux/call2_ensemble.json","w").write(json.dumps({"locs":locs,"params":p,"resp":r.json()}))
