"""The same validated data can be read from MariaDB/MySQL or the packaged export."""
from pathlib import Path
import tomllib
import pandas as pd
import streamlit as st
ROOT=Path(__file__).resolve().parent
TABLES=('il','il_yangin','turkiye_yangin','neden','aylik_risk','kaynak')

def read_tables(config=None):
    if config is None:
        tables={key:pd.read_csv(ROOT/'veri'/(key+'.csv')) for key in TABLES}
    else:
        import pymysql
        with pymysql.connect(**config,charset='utf8mb4',connect_timeout=4,read_timeout=12) as conn:
            with conn.cursor() as c:
                tables={}
                for key in TABLES:
                    c.execute('SELECT * FROM `'+key+'`')
                    tables[key]=pd.DataFrame(c.fetchall(),columns=[x[0] for x in c.description])
    cities=tables['il'][['il_kodu','il']]
    yearly=tables['il_yangin'].merge(cities,on='il_kodu',validate='m:1')
    causes=tables['turkiye_yangin'].merge(tables['neden'],on='neden_id',validate='m:1')
    months=tables['aylik_risk'].merge(cities,on='il_kodu',validate='m:1')
    months.ay=pd.to_datetime(months.ay)
    for df in (months,causes,yearly):
        for k in ('puan','saat','yuksek','hektar','adet','yil'):
            if k in df:df[k]=pd.to_numeric(df[k],errors='raise')
    if len(cities)!=81 or months.duplicated(['il','ay']).any() or months.il.nunique()!=81 or months.groupby('il').size().min()<36:
        raise ValueError('Eksik arşiv')
    if (months.saat!=months.ay.dt.days_in_month*24).any() or len(yearly)!=324 or len(causes)!=20:
        raise ValueError('Eksik dönem')
    return yearly.sort_values('yil'),causes.sort_values(['yil','neden_id']),months.sort_values(['il','ay']),tables['kaynak']

@st.cache_data(ttl=300,show_spinner=False)
def load_history():
    p=ROOT/'.streamlit'/'secrets.toml'
    if p.is_file():
        try:
            cfg=tomllib.loads(p.read_text(encoding='utf-8-sig')).get('mysql')
            if cfg:
                return read_tables(cfg),'MySQL / MariaDB'
        except Exception:
            return read_tables(),'SQL bağlantısı kurulamadı • CSV yedeği'
    return read_tables(),'CSV yedeği'

def season(monthly,place):
    m=monthly[(monthly.il==place)&monthly.ay.dt.year.isin([2023,2024,2025])]
    def ratio(months):
        t=m[m.ay.dt.month.isin(months)]
        if len(t)!=9:raise ValueError('Mevsim için 9 ay gerekli')
        return 100*t.yuksek.sum()/t.saat.sum()
    return ratio([6,7,8]),ratio([12,1,2])
