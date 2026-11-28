from pathlib import Path
import pandas as pd,hashlib,json
P=Path(__file__).resolve().parents[1]; R=P.parents[1]
f=R/'work/additional/2010/Evaluaciones_2010.dta'
w=pd.read_stata(f,columns=['folio','wais_pb_vo'],convert_categoricals=False).rename(columns={'wais_pb_vo':'wais_vocab10'})
assert w.folio.is_unique
d=pd.read_csv(P/'datos/panel4.csv').merge(w,on='folio',how='left',validate='1:1')
assert len(d)==7012
assert d.wais_vocab10.dropna().between(0,80).all()
d.to_csv(P/'datos/panel4_ampliado.csv',index=False)
(P/'tablas/insumo_ampliacion.json').write_text(json.dumps({'archivo':str(f.relative_to(R)),'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'variable':'wais_pb_vo','rango_observado':[float(w.wais_vocab10.min()),float(w.wais_vocab10.max())]},indent=2),encoding='utf8')
print('Marco ampliado',len(d))
