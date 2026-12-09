import httpx, json, sys
locs=[("moucherotte",45.147603,5.639453),("grenoble_vallee",45.19,5.72),("chamechaude",45.28768,5.788153),("revard",45.681905,5.975156),("aix_vallee",45.69,5.91)]
lv=[1000,975,950,925,900,850]
hourly=["temperature_2m","relative_humidity_2m","cloud_cover","cloud_cover_low","cloud_cover_mid","cloud_cover_high","sunshine_duration","shortwave_radiation","direct_radiation","boundary_layer_height","visibility","freezing_level_height"]
hourly+=[f"relative_humidity_{l}hPa" for l in lv]+[f"cloud_cover_{l}hPa" for l in lv]+[f"temperature_{l}hPa" for l in (925,850)]+[f"geopotential_height_{l}hPa" for l in (975,925)]
p={"latitude":",".join(str(a) for _,a,_ in locs),"longitude":",".join(str(b) for _,_,b in locs),"hourly":",".join(hourly),
 "models":"best_match,meteofrance_arome_france_hd,icon_d2,meteoswiss_icon_ch2,ecmwf_ifs025","past_days":3,"forecast_days":7,"timezone":"Europe/Paris"}
r=httpx.get("https://api.open-meteo.com/v1/forecast",params=p,timeout=90)
print(r.status_code,len(r.content), r.headers.get('x-ratelimit-weight','')) 
open("call1_forecast_multimodel.json","w").write(json.dumps({"locs":locs,"params":p,"resp":r.json()}) if r.status_code==200 else r.text)
