"""Construye datos derivados. Ejecutar desde la carpeta ELPI_lenguaje.
Los insumos originales están en ../../work; nunca se sobrescriben.
"""
from pathlib import Path
import json, hashlib, warnings
import numpy as np
import pandas as pd

HERE=Path(__file__).resolve().parents[1]
ROOT=HERE.parents[1]
RAW=ROOT/'work/elpi/ELPI_2012_2024'
ADD=ROOT/'work/additional'
for x in ['datos','tablas','figuras']:(HERE/x).mkdir(exist_ok=True)
manifest=[]
def read(path,cols=None):
    manifest.append({'archivo':str(path.relative_to(ROOT)), 'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    return pd.read_stata(path,convert_categoricals=False,columns=cols)
e12=read(RAW/'2012/datos/evaluaciones_2012.dta',['folio','muestra','edad_meses','tvip_pb','tvip_pt'])
h12=read(RAW/'2012/datos/hogar_2012.dta',['folio','i1','i2'])
c12=read(RAW/'2012/datos/cuidado_infantil_2012.dta',['folio','orden','tramo','e0','e7','e8meses','e8semanas'])
b24=read(RAW/'2024/datos/evaluaciones_2024.dta',['folio','tvip_pb','tvip_pst_hispano','estrato','f_exp','f_exp_1024','f_exp_10121724','f_exp_101224','f_exp_101724'])
i12=read(RAW/'2012/datos/entrevistada_2012.dta',['folio'])
i10=read(ADD/'2010/Entrevistada_2010.dta',['folio','region','area'])
h10=read(ADD/'2010/Hogar_2010.dta',['folio','orden','a16','a18','a19','b2n','d11m','d11t','tot_per'])
e10=read(ADD/'2010/Evaluaciones_2010.dta',['folio','edad_meses','tvip_pb'])
c10=read(ADD/'2010/Cuidado_infantil_2010.dta',['folio','orden_tr','j10'])
i17=read(next((ADD/'2017').glob('Base_Cuidador*.dta')),['folio'])
e17=read(ADD/'2017/Base Evaluaciones ELPI III.dta',['folio','tvip_pb','tvip_ps','edad_mesesr'])
for d in [e12,b24,i12,i10,e10,e17]:assert d.folio.is_unique
sets={'2010':set(i10.folio),'2012':set(i12.folio),'2017':set(i17.folio),'2024':set(b24.folio)}
panel4=set.intersection(*sets.values())
assert panel4==set(b24.loc[b24.f_exp_10121724.notna(),'folio'])
checks=[]
for w in ['f_exp_101224','f_exp_101724','f_exp_10121724']:
    s=set(b24.loc[b24[w].notna(),'folio'])
    for label,panel in [('2010-2012-2024',sets['2010']&sets['2012']&sets['2024']),('2010-2017-2024',sets['2010']&sets['2017']&sets['2024']),('cuatro_rondas',panel4)]:
        checks.append({'peso':w,'panel':label,'n_peso':len(s),'n_panel':len(panel),'diferencia_simetrica':len(s^panel)})
pd.DataFrame(checks).to_csv(HERE/'tablas/contraste_paneles.csv',index=False)
child12=h12[h12.i2==13][['folio','i1']].rename(columns={'i1':'edad_entrevista12'})
child10=h10[h10.a16==13][['folio','a18']].rename(columns={'a18':'sexo'})
carer=h10[h10.orden==1].copy()
assert child12.folio.is_unique and child10.folio.is_unique and carer.folio.is_unique
carer['educ_cuidador10']=carer.b2n.map({**{k:'basica_o_menor' for k in [5,6,7,19]},**{k:'media' for k in [8,9,10,11]},**{k:'superior' for k in range(12,19)}})
valid_amount=carer.d11m.notna()&(carer.d11m!=99)&(carer.d11m>=0)
carer['ingreso_grupo10']=pd.Series(np.nan,index=carer.index,dtype=object)
carer.loc[valid_amount,'ingreso_grupo10']=pd.cut(carer.loc[valid_amount,'d11m'],[-1,250000,450000,np.inf],labels=['bajo','medio','alto']).astype(object)
carer.loc[~valid_amount,'ingreso_grupo10']=carer.loc[~valid_amount,'d11t'].map({1:'bajo',2:'bajo',3:'bajo',4:'medio',5:'medio',6:'alto',7:'alto',8:'alto',9:'alto',10:'alto'})
carer=carer.rename(columns={'a19':'edad_cuidador10','tot_per':'tam_hogar10'})
carer.loc[~carer.edad_cuidador10.between(14,100),'edad_cuidador10']=np.nan
ct=c12[c12.tramo==7].copy(); bad=set(ct.loc[ct.folio.duplicated(keep=False),'folio']); ct=ct[~ct.folio.isin(bad)]
ct['tipo_asistencia']=ct.e7.where((ct.e0==1)&ct.e7.isin([1,2,3,4]))
ct['asistencia']=ct.tipo_asistencia.map({1:1,2:1,3:1,4:0})
d=e12.rename(columns={'edad_meses':'edad_meses12','tvip_pb':'tvip12','tvip_pt':'tvip_est12'}).merge(child12,on='folio',how='left',validate='one_to_one')
d=d.merge(ct[['folio','tipo_asistencia','asistencia','e8meses','e8semanas']],on='folio',how='left',validate='one_to_one')
d=d.merge(b24.rename(columns={'tvip_pb':'tvip24','tvip_pst_hispano':'tvip_est24'}),on='folio',how='left',validate='one_to_one',indicator='enlace24')
for x in [i10,child10,carer[['folio','educ_cuidador10','ingreso_grupo10','edad_cuidador10','tam_hogar10']],e10.rename(columns={'edad_meses':'edad_meses10','tvip_pb':'tvip10'}),e17.rename(columns={'tvip_pb':'tvip17','tvip_ps':'tvip_est17','edad_mesesr':'edad_meses17'})]:
    d=d.merge(x,on='folio',how='left',validate='one_to_one')
d['seguido24']=(d.enlace24=='both').astype(int)
d['elegible_edad']=(d.muestra==1)&d.edad_meses12.between(48,71)&d.edad_entrevista12.isin([4,5])
d['elegible_exposicion']=d.elegible_edad & d.asistencia.notna()
d['analisis_lenguaje']=d.elegible_exposicion & d[['tvip12','tvip_est24']].notna().all(axis=1)
covars=['edad_meses12','sexo','region','area','educ_cuidador10','ingreso_grupo10','edad_cuidador10','tam_hogar10']
d['caso_completo']=d.analisis_lenguaje & d[covars].notna().all(axis=1)
d['panel4']=d.folio.isin(panel4)
d.to_csv(HERE/'datos/base_derivada.csv',index=False)
(HERE/'tablas/insumos_base.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('Enlace original preparado:',len(d))
