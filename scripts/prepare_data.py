"""Make data/real from the original downloads:

    python -I scripts/prepare_data.py peoplesun_ent_anon.csv observations.csv data/real
"""
import sys, pandas as pd
survey, prices, out = sys.argv[1], sys.argv[2], sys.argv[3]
df = pd.read_csv(survey, low_memory=False)
cols = (["entid","state","zone","urca_cat","natweight","q203","q210","q211","q212","q214","q215","q217",
         "q213_1","q216__13","q301__1","q301__5","q302","q305_1","q305_2","q305_3","q305_4","q305_6","q305_7",
         "q307_3","q404","q406","q604_1","q604_2"] + [f"q201__{i}" for i in list(range(1,26))+[96]])
df[cols].to_csv(out+"/peoplesun_enterprises_subset.csv", index=False)
o = pd.read_csv(prices)
o = o[o.fuel=="pms"].sort_values("report_period").drop_duplicates(["period","state"], keep="last")
o = o[["period","state","price","report_period","source"]].sort_values(["state","period"])
o.to_csv(out+"/nbs_petrol_prices.csv", index=False)
print(len(df), len(cols), len(o))
