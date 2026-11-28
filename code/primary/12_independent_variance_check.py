"""Independent stratified Taylor covariance check for the primary domain.

No cluster beyond individuals, no finite-population correction, as in the
documented primary survey specification. All 7,012 frame members are retained
with zero domain contributions outside the 5,016 analyzed participants.
"""
from pathlib import Path
import pandas as pd,numpy as np,json
P=Path(__file__).resolve().parents[1]
fr=pd.read_csv(P/'datos/panel4_ampliado.csv')
mask=fr.analisis.fillna(False).astype(str).str.lower().eq('true')
d=fr.loc[mask].copy();assert len(fr)==7012 and len(d)==5016
x=d[['libros','adultos','edad_meses12','edad_cuidador10','tam_hogar10','tvip12']].astype(float).copy()
x['intercept']=1
for v in ['edad_meses12','tvip12']:x[v+'_sq']=x[v]**2
for v in ['lectura','sexo','region','area','educ_cuidador10','ingreso_grupo10']:
    vals=sorted(d[v].dropna().unique())
    for val in vals[1:]:x[v+'_'+str(val)]=(d[v]==val).astype(float)
X=x.to_numpy();w=d.f_exp_10121724.to_numpy();y=d.tvip_est24.to_numpy()
# Rescaling columns improves conditioning without changing fitted values.
scale=np.sqrt(np.mean(X**2,axis=0));Xs=X/scale
b=np.linalg.lstsq(Xs*np.sqrt(w[:,None]),y*np.sqrt(w),rcond=None)[0]
bread=np.linalg.inv(Xs.T@(Xs*w[:,None]))
scores=np.zeros((len(fr),Xs.shape[1]))
scores[mask]=Xs*((y-Xs@b)*w)[:,None]
meat=np.zeros_like(bread);singletons=[]
for stratum,indices in fr.groupby('estrato').groups.items():
    u=scores[np.asarray(list(indices))];n=len(u)
    if n==1:
        # The only singleton is outside the analytic domain and has zero score.
        assert np.allclose(u,0)
        singletons.append(float(stratum));continue
    uc=u-u.mean(axis=0);meat+=n/(n-1)*(uc.T@uc)
cov=(bread@meat@bread)/scale[:,None]/scale[None,:]
se=np.sqrt(np.diag(cov));ref=pd.read_csv(P/'tablas/modelos.csv');ref=ref[ref.modelo.eq('M2 ponderado')].set_index('termino')
checks=[]
for term in ['lectura2','lectura3','lectura4','libros']:
    col='libros' if term=='libros' else 'lectura_'+str(float(term[-1]))
    value=float(se[list(x.columns).index(col)]);delta=abs(value-float(ref.loc[term,'se']))
    checks.append(dict(termino=term,se_numpy=value,se_survey=float(ref.loc[term,'se']),diferencia_absoluta=delta))
    assert delta<1e-7,(term,delta)
report={'n_marco':len(fr),'n_dominio':len(d),'estratos':fr.estrato.nunique(),'estratos_unitarios_fuera_dominio':singletons,'comprobaciones':checks,'alcance':'Covarianza linealizada estratificada del M2 principal, sin FPC, con contribuciones cero fuera del dominio. No valida otras especificaciones ni todos los supuestos del diseño.'}
(P/'tablas/verificacion_varianza_independiente.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print(json.dumps(report,indent=2))
