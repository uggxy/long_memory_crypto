import pandas as pd, numpy as np
pd.set_option("display.width",250); pd.set_option("display.max_rows",300)
A,B="3iq_w500_3iq","clip8_w500_3iq"
a=pd.read_csv(f"results/{A}/backtest_summary.csv"); b=pd.read_csv(f"results/{B}/backtest_summary.csv")
k=["asset","model","horizon","alpha","tail"]; m=a.merge(b,on=k,suffixes=("_a","_b"))
m["dfz0"]=m.fz0_b-m.fz0_a
print("rows",len(m)); print("max |dFZ0| by asset:\n",m.groupby("asset").dfz0.apply(lambda s:s.abs().max()).round(4).to_dict())
oth=m[~m.asset.isin(["HBAR","AVAX","XRP"])]; print("other assets max |dFZ0|",oth.dfz0.abs().max())
for c in ("kupiec_p","cc_p"):
    ra=(m[c+"_a"]<.05); rb=(m[c+"_b"]<.05); print(c,"rejections base",ra.sum(),"clip",rb.sum(),"changed cells",(ra!=rb).sum())
print(m[(m.model.isin(["FIGARCH_t","GARCH_t"]))&m.asset.isin(["HBAR","AVAX","XRP"])&(m.horizon==1)].groupby(["asset","model"]).dfz0.mean().round(4).to_string())
# DM FIGARCH vs others pooled: rerun on clip dir
