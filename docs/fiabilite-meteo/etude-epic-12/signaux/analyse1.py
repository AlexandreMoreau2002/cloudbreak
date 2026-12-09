import json,collections
d=json.load(open('call1_forecast_multimodel.json'));r=d['resp'];names=[l[0] for l in d['locs']]
M=['best_match','meteofrance_arome_france_hd','icon_d2','meteoswiss_icon_ch2','ecmwf_ifs025']
def g(i,var,m):
    h=r[i]['hourly']
    return h.get(f"{var}_{m}") 
if __name__=="__main__":
    print([x['elevation'] for x in r]); h=r[0]['hourly']; print(len(h['time']),h['time'][0],h['time'][-1])
    for m in M:
        row=[]
        for var in ['cloud_cover_low','cloud_cover_mid','sunshine_duration','shortwave_radiation','direct_radiation','boundary_layer_height','visibility','freezing_level_height','relative_humidity_975hPa','relative_humidity_950hPa','cloud_cover_975hPa','cloud_cover_950hPa','relative_humidity_1000hPa']:
            v=g(0,var,m); row.append(f"{var}:{sum(x is not None for x in v) if v else 'abs'}")
        print(m,' '.join(row))
