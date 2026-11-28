from pathlib import Path
import pandas as pd,numpy as np,json,hashlib
P=Path(__file__).resolve().parents[1];R=P.parents[1]
d=pd.read_csv(P/'datos/base_derivada.csv')
raw=R/'work/elpi/ELPI_2012_2024'
e=pd.read_stata(raw/'2012/datos/evaluaciones_2012.dta',columns=['folio','hm2_15','hm2_16'],convert_categoricals=False)
i=pd.read_stata(raw/'2012/datos/entrevistada_2012.dta',columns=['folio','f21a_m_t'],convert_categoricals=False)
h=pd.read_stata(R/'work/additional/2010/Hogar_2010.dta',columns=['folio','orden','b2n'],convert_categoricals=False)
d=d.merge(e,on='folio',validate='1:1').merge(i,on='folio',how='left',validate='1:1')
special=set(h.loc[(h.orden==1)&(h.b2n==7),'folio']);d.loc[d.folio.isin(special),'educ_cuidador10']=np.nan
for old,new in [('hm2_15','libros'),('hm2_16','adultos')]:d[new]=d[old].where(d[old].isin([0,1]))
d['lectura']=d.f21a_m_t.where(d.f21a_m_t.isin([1,2,3,4]))
d['elegible']=(d.muestra==1)&d.edad_meses12.between(36,71)
cols=['libros','adultos','lectura','tvip12','edad_meses12','sexo','region','area','educ_cuidador10','ingreso_grupo10','edad_cuidador10','tam_hogar10']
d['basal_completo']=d.elegible&d[cols].notna().all(axis=1)
d['observado']=d.tvip_est24.notna().astype(int)
d['analisis']=d.basal_completo&d.observado.eq(1)
b=pd.read_stata(raw/'2024/datos/evaluaciones_2024.dta',columns=['folio','estrato','f_exp_10121724'],convert_categoricals=False)
fr=b[b.f_exp_10121724.notna()].merge(d.drop(columns=['estrato','f_exp_10121724']),on='folio',how='left',validate='1:1')
d.to_csv(P/'datos/base.csv',index=False);fr.to_csv(P/'datos/panel4.csv',index=False)
flow=[('Cohorte original evaluada 2012',(d.muestra==1).sum()),('Edad 36-71 meses',d.elegible.sum()),('HOME2 y lectura validos',(d.elegible&d[['libros','adultos','lectura']].notna().all(axis=1)).sum()),('Variables basales completas',d.basal_completo.sum()),('Resultado 2024 observado',d.analisis.sum()),('Dominio ponderado cuatro rondas',(d.analisis&d.f_exp_10121724.notna()).sum())]
pd.DataFrame(flow,columns=['etapa','n']).to_csv(P/'tablas/flujo.csv',index=False)
miss=d.loc[d.elegible,cols+['tvip_est24','tvip17']].isna().sum().reset_index();miss.columns=['variable','faltantes'];miss['n_elegible']=d.elegible.sum();miss.to_csv(P/'tablas/faltantes.csv',index=False)
files=[P/'datos/base_derivada.csv',raw/'2012/datos/evaluaciones_2012.dta',raw/'2012/datos/entrevistada_2012.dta',R/'work/additional/2010/Hogar_2010.dta',raw/'2024/datos/evaluaciones_2024.dta']
(P/'tablas/insumos.json').write_text(json.dumps([{'archivo':str(f.relative_to(R)),'sha256':hashlib.sha256(f.read_bytes()).hexdigest()} for f in files],indent=2))
print(flow);print(pd.crosstab(d.loc[d.elegible,'lectura'],d.loc[d.elegible,'libros']))
