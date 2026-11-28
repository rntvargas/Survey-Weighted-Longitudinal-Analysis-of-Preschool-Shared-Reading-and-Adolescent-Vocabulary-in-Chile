from pathlib import Path
import pandas as pd
P=Path(__file__).resolve().parents[1];R=P.parents[1]
d=pd.read_csv(P/'datos/base.csv')
h=pd.read_stata(R/'work/additional/2010/Hogar_2010.dta',columns=['folio','orden','b2n'],convert_categoricals=False)
special=set(h.loc[(h.orden==1)&(h.b2n==7),'folio'])
s=d.loc[d.elegible & d[['tvip_est24','tvip12','lectura','libros','adultos']].notna().all(axis=1) & ~d.folio.isin(special)].copy()
assert len(s)==6586
assert s[['educ_cuidador10','ingreso_grupo10']].notna().all(axis=1).sum()==6295
s.to_csv(P/'datos/imputacion_categorica.csv',index=False)
print('Muestra de sensibilidad:',len(s))
