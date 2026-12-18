import requests
import pandas as pd
import streamlit as st

@st.cache_data(ttl=900)
def hava_durumu_getir(enlem,boylam):
    fields=['temperature_2m','relative_humidity_2m','wind_speed_10m','wind_direction_10m','precipitation']
    r=requests.get('https://api.open-meteo.com/v1/forecast',params={'latitude':enlem,'longitude':boylam,'current':','.join(fields),'timezone':'Europe/Istanbul'},timeout=20)
    r.raise_for_status()
    data=r.json()['current']
    return dict(zip(['Sicaklik','Nem','Ruzgar','Ruzgar_Yonu','Yagis','Veri_Zamani'],[data[f] for f in fields+['time']]))

def tum_ilcelerin_hava_durumu(ilceler):
    return pd.DataFrame([{**x.to_dict(),**hava_durumu_getir(x['Enlem'],x['Boylam'])} for _,x in ilceler.iterrows()])
