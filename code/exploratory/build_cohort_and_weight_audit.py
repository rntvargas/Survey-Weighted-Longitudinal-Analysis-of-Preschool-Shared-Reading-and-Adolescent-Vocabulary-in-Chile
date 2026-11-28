# %% [markdown]
# # ELPI con Python: primera exploración longitudinal
# **2012 → 2024 · Cuaderno 01 · Elaborado para Renato y su compañera de Educación Inicial**
#
# Este cuaderno abre los archivos originales, verifica las unidades de observación,
# construye una cohorte y produce tablas, gráficos y una primera comparación predictiva.
# La pregunta de trabajo es: **¿qué relación tienen los recursos y las interacciones
# del hogar en la etapa preescolar con el vocabulario receptivo en la adolescencia?**
# La parte predictiva evalúa si algunos ítems del hogar aportan información adicional
# al vocabulario inicial y a características familiares básicas.
#
# En Google Colab: abre este `.ipynb`, selecciona **Entorno de ejecución → Ejecutar todas**
# y sube `ELPI_2012_2024.zip` cuando se solicite. No necesitas instalar Stata.
# En tu laptop, también puedes usar Jupyter o VS Code: coloca la carpeta de datos junto
# al cuaderno. Para ejecutar el `.py`: `python analisis_elpi.py`.
#
# **Alcance:** resultados exploratorios de la muestra observada, sin ponderación.
# Hay una inconsistencia de cobertura en los ponderadores longitudinales que se audita
# más abajo. Este cuaderno no estima efectos causales ni resultados nacionales.

# %%
from pathlib import Path
import os
import sys
import json
import hashlib
import zipfile
import platform
import importlib.metadata

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.linear_model import Ridge
from sklearn.dummy import DummyRegressor
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

if 'display' not in globals():
    try:
        from IPython.display import display
    except ImportError:
        def display(obj):
            print(obj.to_string() if hasattr(obj, 'to_string') else obj)

pd.set_option('display.max_columns', 14)
pd.set_option('display.precision', 3)
plt.rcParams.update({'font.size': 11, 'axes.spines.top': False,
                     'axes.spines.right': False, 'figure.dpi': 110})
SEED = 42
# Puedes cambiar estas rutas. La variable de entorno es opcional.
DATA_DIR = Path(os.environ.get('ELPI_DATA_DIR', 'ELPI_2012_2024'))
SALIDA = Path('resultados_elpi')
SALIDA.mkdir(exist_ok=True)
VERSIONES = {'python': platform.python_version()}
for paquete in ['numpy', 'pandas', 'matplotlib', 'scikit-learn']:
    VERSIONES[paquete] = importlib.metadata.version(paquete)
print('Versiones:', VERSIONES)

# %% [markdown]
# ## 1. Encontrar los datos
# El programa reconoce el ZIP o la carpeta descomprimida. Si usas otra ubicación,
# cambia `DATA_DIR` en la celda anterior; en Windows puedes usar
# `Path(r'C:\Users\TU_USUARIO\Downloads\ELPI_2012_2024')`.
# Los resultados se escriben en una carpeta independiente de los datos originales.

# %%
def tiene_datos(ruta):
    return (ruta / '2012/datos/evaluaciones_2012.dta').is_file()

def buscar_carpeta():
    candidatos = [DATA_DIR, DATA_DIR / 'ELPI_2012_2024',
                  Path.cwd(), Path.cwd() / 'ELPI_2012_2024']
    return next((p.resolve() for p in candidatos if tiene_datos(p)), None)

encontrada = buscar_carpeta()
if encontrada is None:
    zips = sorted(Path.cwd().glob('ELPI_2012_2024*.zip'))
    if not zips:
        try:
            from google.colab import files
        except ImportError:
            pass
        else:
            print('Selecciona el archivo ELPI_2012_2024.zip que descargaste.')
            files.upload()
            zips = sorted(Path.cwd().glob('ELPI_2012_2024*.zip'))
    if not zips:
        raise FileNotFoundError('Coloca ELPI_2012_2024.zip junto al cuaderno o ajusta DATA_DIR.')
    archivo_zip = zips[-1]
    destino = Path.cwd().resolve()
    with zipfile.ZipFile(archivo_zip) as z:
        for miembro in z.infolist():
            objetivo = (destino / miembro.filename).resolve()
            if destino != objetivo and destino not in objetivo.parents:
                raise ValueError('El ZIP contiene una ruta no válida.')
        z.extractall(destino)
    encontrada = buscar_carpeta()
if encontrada is None:
    raise FileNotFoundError('La estructura debe contener 2012/datos y 2024/datos.')
DATA_DIR = encontrada
print('Datos encontrados. Carpeta:', DATA_DIR.name)

# %% [markdown]
# ## 2. Abrir Stata conservando las etiquetas
# `convert_categoricals=False` conserva los códigos numéricos originales. Los valores
# perdidos de Stata se leen como `NaN`. Guardamos las etiquetas por separado.
# **Nunca reemplaces 88 y 99 en toda la base:** 99 puede ser un puntaje real de TVIP.
# Las recodificaciones deben definirse variable por variable con su cuestionario.

# %%
metadatos = {}

def leer_dta(relativa, columnas=None):
    ruta = DATA_DIR / relativa
    with pd.read_stata(ruta, iterator=True, convert_categoricals=False) as lector:
        metadatos[relativa] = {'etiquetas_variables': lector.variable_labels(),
                              'etiquetas_valores': lector.value_labels()}
        df = lector.read(columns=columnas, convert_categoricals=False)
    if 'folio' in df:
        s = pd.to_numeric(df['folio'], errors='raise')
        if s.isna().any() or not np.isfinite(s).all() or not (s == np.floor(s)).all():
            raise ValueError(f'Folio ausente o no entero en {relativa}')
        df['folio'] = s.astype('int64')
    return df

e12 = leer_dta('2012/datos/evaluaciones_2012.dta')
e24 = leer_dta('2024/datos/evaluaciones_2024.dta')
h12 = leer_dta('2012/datos/hogar_2012.dta', ['folio', 'i2', 'i4', 'j2n'])
i12 = leer_dta('2012/datos/entrevistada_2012.dta', ['folio', 'region'])
r24 = leer_dta('2024/datos/responsable_principal_2024.dta',
              ['folio', 'tipo_persona', 'edad'])

inventario = pd.DataFrame([
    {'base': nombre, 'filas_leidas': len(df), 'columnas_leidas': df.shape[1],
     'folios_distintos': df.folio.nunique(), 'folio_unico': df.folio.is_unique}
    for nombre, df in [('Evaluaciones 2012', e12), ('Evaluaciones 2024', e24),
                      ('Hogar 2012 — columnas seleccionadas', h12),
                      ('Entrevistada 2012 — columnas seleccionadas', i12),
                      ('Responsable 2024 — columnas seleccionadas', r24)]])
display(inventario)
for nombre, df in [('e12', e12), ('e24', e24), ('i12', i12)]:
    assert df.folio.is_unique, f'{nombre}: revisar duplicados antes de unir'

manifest_path = DATA_DIR / 'fuentes_y_verificacion.json'
verificacion = []
if manifest_path.exists():
    manifiesto = json.loads(manifest_path.read_text(encoding='utf-8'))
    for item in manifiesto:
        if item['archivo'] not in metadatos:
            continue
        huella = hashlib.sha256()
        with (DATA_DIR / item['archivo']).open('rb') as f:
            for bloque in iter(lambda: f.read(1024 * 1024), b''):
                huella.update(bloque)
        coincide = huella.hexdigest() == item['sha256_archivo']
        verificacion.append({'archivo': item['archivo'], 'sha256_correcto': coincide})
    assert all(x['sha256_correcto'] for x in verificacion), 'Archivo modificado respecto al paquete.'
    print('Verificación SHA-256 correcta para las', len(verificacion), 'bases utilizadas.')
else:
    print('Sin manifiesto: se omite la comparación de hashes.')

# %% [markdown]
# ## 3. Una fila por participante
# El enlace entre rondas se hace mediante `folio`. La base Hogar tiene varias personas
# por folio. Seleccionamos al niño (`i2=13`) y a la madre biológica conviviente (`i2=1`)
# según las etiquetas de 2012. La edad de 2024 proviene del adolescente seleccionado
# (`tipo_persona=1`); `conf_edad` de Evaluaciones no es una edad general de la muestra.
#
# La educación corresponde a la **madre biológica que vive en el hogar**, no
# necesariamente a la cuidadora principal. Los códigos 88 y 99 de `j2n` se recodifican
# como ausentes. Conservamos por separado la ausencia de una madre en el registro.
# El tamaño del hogar es el número de integrantes registrados por folio.

# %%
menor = h12.loc[h12.i2.eq(13), ['folio', 'i4']].rename(columns={'i4': 'sexo_2012'})
madre = h12.loc[h12.i2.eq(1), ['folio', 'j2n']].copy()
madre['madre_conviviente_registrada'] = 1
madre['educ_madre_codigo_2012'] = madre.pop('j2n').replace({88: np.nan, 99: np.nan})
tamano = h12.groupby('folio').size().rename('integrantes_hogar_2012').reset_index()
edad24 = r24.loc[r24.tipo_persona.eq(1), ['folio', 'edad']].rename(
    columns={'edad': 'edad_2024_anios'})
for nombre, df in [('menor', menor), ('madre', madre), ('edad24', edad24)]:
    assert df.folio.is_unique, f'Más de un registro por folio en {nombre}'

HOME = ['hm2_1', 'hm2_2', 'hm2_4', 'hm2_5', 'hm2_10', 'hm2_11', 'hm2_15']
PESOS = ['f_exp', 'f_exp_1024', 'f_exp_101224', 'f_exp_101724', 'f_exp_10121724']
base12 = e12[['folio', 'edad_meses', 'tvip_pt'] + HOME].rename(
    columns={'edad_meses': 'edad_2012_meses', 'tvip_pt': 'tvip_2012'})
base12 = base12.merge(menor, on='folio', how='left', validate='one_to_one')
base12 = base12.merge(madre, on='folio', how='left', validate='one_to_one')
base12 = base12.merge(tamano, on='folio', how='left', validate='one_to_one')
base12 = base12.merge(i12.rename(columns={'region': 'region_2012'}), on='folio',
                      how='left', validate='one_to_one')
base12['madre_conviviente_registrada'] = base12['madre_conviviente_registrada'].fillna(0).astype(int)
base24 = e24[['folio', 'tvip_pst_hispano', 'estrato'] + PESOS].rename(
    columns={'tvip_pst_hispano': 'tvip_2024', 'estrato': 'estrato_2024'})
base24 = base24.merge(edad24, on='folio', how='left', validate='one_to_one')
enlace = base12.merge(base24, on='folio', how='outer', validate='one_to_one', indicator=True)
print('Evaluaciones presentes en ambas rondas:', int(enlace['_merge'].eq('both').sum()))

# %% [markdown]
# ## 4. Definir la cohorte antes de modelar
# Seleccionamos participantes de **36 a 71 meses en 2012** (3–5 años cumplidos), con
# evaluación en 2024 y ambos puntajes de vocabulario disponibles. Es una decisión
# inicial para concentrarnos en la etapa preescolar; no representa a todos los niños
# de ELPI. La selección por disponibilidad puede producir sesgo de seguimiento.
#
# TVIP evalúa vocabulario receptivo. Usamos los puntajes estandarizados suministrados:
# `tvip_pt` en 2012 y `tvip_pst_hispano` en 2024. La etiqueta de 2012 dice “Puntaje T”;
# no suponemos la métrica convencional de media 50. **No restamos los puntajes entre
# rondas para afirmar crecimiento**: primero habría que verificar su comparabilidad.

# %%
preescolar = enlace.loc[enlace.edad_2012_meses.between(36, 71)].copy()
seguidos = preescolar['_merge'].eq('both')
analizables = seguidos & preescolar[['tvip_2012', 'tvip_2024']].notna().all(axis=1)
preescolar['incluido_analisis'] = analizables.astype(int)
cohorte = preescolar.loc[analizables].drop(columns=['_merge']).copy().reset_index(drop=True)
assert cohorte.folio.is_unique
assert cohorte[['tvip_2012', 'tvip_2024']].notna().all().all()
assert cohorte[HOME].isin([0, 1]).where(cohorte[HOME].notna(), True).all().all()

flujo = pd.DataFrame({
    'etapa': ['Evaluaciones 2012', '36–71 meses en 2012',
              'Con evaluación 2024', 'Con ambos puntajes TVIP'],
    'n': [len(e12), len(preescolar), int(seguidos.sum()), len(cohorte)]})
flujo['porcentaje_sobre_preescolares_2012'] = flujo.n / len(preescolar) * 100
flujo.loc[0, 'porcentaje_sobre_preescolares_2012'] = np.nan
display(flujo)
print('Edades observadas en 2024:', int(cohorte.edad_2024_anios.min()), 'a',
      int(cohorte.edad_2024_anios.max()), 'años.')

seleccion = preescolar.groupby('incluido_analisis').agg(
    n=('folio', 'size'), edad_media_meses=('edad_2012_meses', 'mean'),
    tvip_inicial_n=('tvip_2012', 'count'), tvip_inicial_media=('tvip_2012', 'mean'),
    libros_n_observado=('hm2_15', 'count'), proporcion_10_libros=('hm2_15', 'mean'))
seleccion.index = seleccion.index.map({0: 'Fuera del análisis', 1: 'Incluidos'})
print('Comparación inicial de selección; denominadores observados por variable:')
display(seleccion)

# %% [markdown]
# ## 5. Auditar los ponderadores
# En los archivos descargados, `f_exp_101224` está etiquetado para 2010–2012–2024,
# pero algunos folios con ese peso no aparecen en la entrevista de 2012.
# `f_exp_101724` está etiquetado para 2010–2017–2024 y su cobertura coincide con los
# folios que sí tienen entrevista en 2012. Esto **sugiere una inconsistencia**;
# no demuestra por sí solo que deban intercambiarse los pesos.
#
# Por eso no elegimos un peso automáticamente. Antes de inferir a la población,
# se necesita aclaración del productor, población objetivo, tratamiento de pérdidas
# y diseño muestral. Los pesos se conservan para esa etapa. Los resultados de las
# siguientes celdas, incluidas las métricas predictivas, son **sin ponderar**.

# %%
entrevista12 = e24.folio.isin(i12.folio)
auditoria_pesos = []
for w in PESOS:
    disponible = e24[w].notna() & e24[w].gt(0)
    auditoria_pesos.append({
        'ponderador': w, 'peso_positivo_n': int(disponible.sum()),
        'con_entrevista_2012': int((disponible & entrevista12).sum()),
        'sin_entrevista_2012': int((disponible & ~entrevista12).sum()),
        'entrevista_2012_sin_peso': int((~disponible & entrevista12).sum()),
        'cohorte_con_peso': int(cohorte[w].gt(0).sum())})
auditoria_pesos = pd.DataFrame(auditoria_pesos)
display(auditoria_pesos)

# %% [markdown]
# ## 6. Describir y visualizar
# Exploramos ítems individuales del hogar. Por ejemplo, `hm2_15=1` indica que se
# observaron al menos diez libros infantiles. Un cero significa que no se cumplió
# ese criterio, no necesariamente que el hogar tuviera cero libros.
# No construimos un “HOME total”: hay distintos módulos, ítems de sentido inverso
# y requisitos de validación. Tampoco son todos indicadores de práctica habitual:
# varios registran lo observado durante la visita.

# %%
DESCRIPCIONES_HOME = {
    'hm2_1': 'Conversación con el niño durante la visita',
    'hm2_2': 'Respuesta verbal a solicitudes o preguntas',
    'hm2_4': 'Elogios al niño durante la visita',
    'hm2_5': 'Afecto físico durante la visita',
    'hm2_10': 'Juegos que enseñan colores o tamaños',
    'hm2_11': 'Presencia de al menos tres rompecabezas',
    'hm2_15': 'Presencia de al menos diez libros infantiles'}
VARIABLES = ['edad_2012_meses', 'edad_2024_anios', 'tvip_2012', 'tvip_2024',
             'sexo_2012', 'educ_madre_codigo_2012', 'integrantes_hogar_2012'] + HOME
faltantes = pd.DataFrame({'variable': VARIABLES,
    'faltantes_n': [int(cohorte[c].isna().sum()) for c in VARIABLES],
    'faltantes_pct': [cohorte[c].isna().mean() * 100 for c in VARIABLES]})
faltantes = faltantes.sort_values('faltantes_pct', ascending=False)
descriptivos = cohorte[['edad_2012_meses', 'edad_2024_anios', 'tvip_2012',
                       'tvip_2024', 'integrantes_hogar_2012']].describe().T
display(descriptivos)
display(faltantes)

fig, ax = plt.subplots(1, 2, figsize=(12, 4.8), layout='constrained')
mostrar = faltantes[faltantes.faltantes_n.gt(0)].sort_values('faltantes_pct')
ax[0].barh(mostrar.variable, mostrar.faltantes_pct, color='#287c8e')
ax[0].set(xlabel='Datos ausentes (%)', title='Faltantes en la cohorte analítica')
ax[0].set_xlim(0, max(5, mostrar.faltantes_pct.max() * 1.25))
ax[1].hist(cohorte.tvip_2024, bins=25, color='#287c8e', edgecolor='white')
ax[1].set(xlabel='TVIP 2024 · puntaje estandarizado', ylabel='Participantes',
          title=f'Vocabulario en 2024 · n = {len(cohorte):,}')
fig.suptitle('Exploración de la muestra · sin ponderar', fontweight='bold')
fig.savefig(SALIDA / '01_faltantes_y_vocabulario.png', dpi=180, bbox_inches='tight')
plt.show()

# %%
grupos_libros = cohorte.groupby('hm2_15', dropna=False).agg(
    n=('folio', 'size'), media_tvip_2024=('tvip_2024', 'mean'),
    mediana_tvip_2024=('tvip_2024', 'median'), sd_tvip_2024=('tvip_2024', 'std'),
    media_tvip_2012=('tvip_2012', 'mean'))
display(grupos_libros)
print('hm2_15: 0 = no cumple criterio; 1 = cumple; NaN = sin observación.')
correlacion = cohorte[['tvip_2012', 'tvip_2024']].corr().iloc[0, 1]
print(f'Correlación de Pearson entre puntajes: {correlacion:.3f} (sin ponderar).')

fig, ax = plt.subplots(1, 2, figsize=(12, 4.8), layout='constrained')
hexag = ax[0].hexbin(cohorte.tvip_2012, cohorte.tvip_2024, gridsize=32,
                    mincnt=1, cmap='viridis')
fig.colorbar(hexag, ax=ax[0], label='Participantes por hexágono')
ax[0].set(xlabel='TVIP 2012 · puntaje suministrado',
          ylabel='TVIP 2024 · puntaje estandarizado', title=f'Persistencia de puntajes · r = {correlacion:.2f}')
datos_cajas = [cohorte.loc[cohorte.hm2_15.eq(v), 'tvip_2024'].to_numpy() for v in [0, 1]]
ax[1].boxplot(datos_cajas, patch_artist=True, showfliers=False,
              boxprops={'facecolor': '#a9d8df'}, medianprops={'color': '#123d4a', 'linewidth': 2})
ax[1].set_xticks([1, 2], [f'No cumple\nn = {len(datos_cajas[0]):,}', f'Cumple\nn = {len(datos_cajas[1]):,}'])
ax[1].set(xlabel='Criterio: al menos diez libros infantiles en 2012',
          ylabel='TVIP 2024 · puntaje estandarizado', title='Comparación descriptiva sin ajustar')
fig.suptitle('Asociaciones observadas · sin ponderar', fontweight='bold')
fig.supxlabel('Cajas: mediana y rango intercuartílico; bigotes de 1,5 × RIC. Puntos aislados ocultos, conservados en el análisis.', fontsize=8)
fig.savefig(SALIDA / '02_relaciones_vocabulario.png', dpi=180, bbox_inches='tight')
plt.show()
print('Una diferencia entre grupos puede reflejar condiciones económicas, educación familiar,')
print('vocabulario previo y selección de participantes. No identifica el efecto de los libros.')

# %% [markdown]
# ## 7. Primer modelo predictivo, como punto de partida
# La variable a predecir es continua, por eso empezamos con **regresión Ridge**.
# Comparamos tres modelos: media del entrenamiento; características básicas de 2012;
# y las mismas características más siete ítems del hogar. El vocabulario de 2012
# forma parte de los dos modelos Ridge para evaluar aporte adicional.
#
# Reservamos tres regiones de 2012 mediante una semilla fija. El entrenamiento y la
# prueba no comparten regiones. Es una única partición geográfica interna, no una
# validación externa ni una evaluación representativa del país. El porcentaje de
# personas reservado puede diferir del porcentaje de regiones.
#
# La imputación y la estandarización se ajustan **solo con el entrenamiento**, dentro
# de `Pipeline`. No imputamos el resultado TVIP. Usamos mediana para predictores
# numéricos, y una categoría explícita para datos categóricos ausentes. La educación
# materna se trata como categoría para no asumir distancias iguales entre códigos.
# Se fija `alpha=1` con propósito didáctico; no se elige mirando la prueba.
#
# MAE y RMSE se expresan en puntos de TVIP: menor es mejor. R² mide mejora frente
# a usar la media del resultado de prueba y puede ser negativo. El modelo “Media”
# utiliza exclusivamente la media de entrenamiento. No hay p-valores ni afirmaciones
# de significancia. Para el paper hará falta una evaluación más completa y definir
# si el objetivo principal será explicación, predicción o ambos.

# %%
NUMERICAS = ['edad_2012_meses', 'tvip_2012', 'integrantes_hogar_2012']
CATEGORICAS = ['sexo_2012', 'educ_madre_codigo_2012', 'madre_conviviente_registrada']
datos_modelo = cohorte.loc[cohorte.region_2012.notna()].copy().reset_index(drop=True)
print('Excluidos del ejemplo predictivo por región ausente:', len(cohorte) - len(datos_modelo))
assert datos_modelo.region_2012.nunique() > 3
for c in CATEGORICAS + HOME:
    datos_modelo[c] = datos_modelo[c].map(lambda x: str(int(x)) if pd.notna(x) else np.nan)
separador = GroupShuffleSplit(n_splits=1, test_size=3, random_state=SEED)
itrain, itest = next(separador.split(datos_modelo, groups=datos_modelo.region_2012))
train, test = datos_modelo.iloc[itrain].copy(), datos_modelo.iloc[itest].copy()
assert set(train.region_2012).isdisjoint(set(test.region_2012))
assert set(train.folio).isdisjoint(set(test.folio))
print('Entrenamiento:', len(train), '| Prueba:', len(test))
print('Regiones de prueba (códigos de 2012):', sorted(test.region_2012.unique().astype(int).tolist()))

def ridge_con_preprocesamiento(categoricas):
    numerico = Pipeline([('imputacion', SimpleImputer(strategy='median')),
                         ('escala', StandardScaler())])
    categorico = Pipeline([('imputacion', SimpleImputer(strategy='constant', fill_value='Sin dato')),
                           ('codificacion', OneHotEncoder(handle_unknown='ignore'))])
    preproceso = ColumnTransformer([('numericas', numerico, NUMERICAS),
                                    ('categoricas', categorico, categoricas)], remainder='drop')
    return Pipeline([('preproceso', preproceso), ('modelo', Ridge(alpha=1.0, solver='lsqr'))])

modelos = {'Media de entrenamiento': DummyRegressor(strategy='mean'),
           'Ridge: variables básicas': ridge_con_preprocesamiento(CATEGORICAS),
           'Ridge: básicas + hogar': ridge_con_preprocesamiento(CATEGORICAS + HOME)}
metricas_lista = []
predicciones = test[['folio', 'region_2012', 'tvip_2024']].copy()
for nombre, modelo in modelos.items():
    # El dummy ignora X; las pipelines solo seleccionan predictores de 2012.
    Xtrain, Xtest = train[NUMERICAS + CATEGORICAS + HOME], test[NUMERICAS + CATEGORICAS + HOME]
    modelo.fit(Xtrain, train.tvip_2024)
    pred = modelo.predict(Xtest)
    predicciones[nombre] = pred
    metricas_lista.append({'modelo': nombre, 'n_prueba': len(test),
        'MAE': mean_absolute_error(test.tvip_2024, pred),
        'RMSE': np.sqrt(mean_squared_error(test.tvip_2024, pred)),
        'R2': r2_score(test.tvip_2024, pred)})
metricas = pd.DataFrame(metricas_lista)
display(metricas)
particion = datos_modelo[['folio', 'region_2012']].copy()
particion['particion'] = 'entrenamiento'
particion.loc[itest, 'particion'] = 'prueba'
print('La mejora al añadir hogar, si aparece, es predictiva y depende de esta partición.')
print('La imputación por mediana de este ejemplo no sustituye un análisis de datos faltantes para inferencia.')

# %% [markdown]
# ## 8. Exportar lo necesario para continuar
# Se guardan la cohorte sin imputar, tablas, diccionarios originales, predicciones,
# partición de entrenamiento/prueba y versiones. Los valores ausentes del CSV quedan
# vacíos. Los gráficos PNG están en la misma carpeta. La cohorte incluye `folio`
# únicamente como clave de enlace; nunca se utiliza como predictor.

# %%
tablas = {'inventario': inventario, 'flujo_cohorte': flujo,
          'seleccion_seguimiento': seleccion.reset_index(), 'faltantes': faltantes,
          'descriptivos': descriptivos.reset_index(names='variable'),
          'libros_y_vocabulario': grupos_libros.reset_index(),
          'auditoria_ponderadores': auditoria_pesos, 'metricas_prueba': metricas,
          'cohorte_2012_2024': cohorte, 'particion_modelo': particion,
          'predicciones_prueba': predicciones}
for nombre, tabla in tablas.items():
    tabla.to_csv(SALIDA / f'{nombre}.csv', index=False, encoding='utf-8-sig')

diccionario_derivado = {
    'folio': 'Clave longitudinal original; no predictor',
    'edad_2012_meses': 'Evaluaciones 2012: edad_meses',
    'tvip_2012': 'Evaluaciones 2012: tvip_pt, puntaje suministrado',
    'tvip_2024': 'Evaluaciones 2024: tvip_pst_hispano',
    'edad_2024_anios': 'Responsable 2024: edad, tipo_persona=1',
    'sexo_2012': 'Hogar 2012: i4, i2=13; 1=hombre, 2=mujer',
    'educ_madre_codigo_2012': 'Hogar 2012: j2n, i2=1; 88/99 a NaN',
    'madre_conviviente_registrada': '1=registro i2=1 en Hogar 2012; 0=sin ese registro',
    'integrantes_hogar_2012': 'Número de filas del hogar por folio en 2012',
    'region_2012': 'Entrevistada 2012: region; código de 2012',
    'estrato_2024': 'Evaluaciones 2024: estrato; no predictor',
    'incluido_analisis': '1=cumple edad y dispone de ambos puntajes; cohorte exploratoria',
    **{c: f'Evaluaciones 2012: {c}. {DESCRIPCIONES_HOME[c]}; 0/1/NaN' for c in HOME},
    **{w: 'Ponderador original 2024 conservado; no utilizado; ver auditoría' for w in PESOS}}
pd.DataFrame(diccionario_derivado.items(), columns=['variable', 'descripcion']).to_csv(
    SALIDA / 'diccionario_cohorte.csv', index=False, encoding='utf-8-sig')

def json_seguro(obj):
    if isinstance(obj, dict):
        return {str(k): json_seguro(v) for k, v in obj.items()}
    if isinstance(obj, (tuple, list)):
        return [json_seguro(v) for v in obj]
    if isinstance(obj, np.generic):
        return obj.item()
    return obj

(SALIDA / 'etiquetas_stata_originales.json').write_text(
    json.dumps(json_seguro(metadatos), ensure_ascii=False, indent=2), encoding='utf-8')
resumen = {'n_cohorte': len(cohorte), 'n_preescolar_2012': len(preescolar),
           'n_seguimiento_2024': int(seguidos.sum()), 'sin_ponderacion': True,
           'correlacion_tvip': float(correlacion), 'semilla': SEED,
           'versiones': VERSIONES, 'verificacion_archivos': verificacion,
           'regiones_prueba_2012': sorted(test.region_2012.unique().astype(int).tolist()),
           'metricas_prueba': metricas.to_dict(orient='records')}
(SALIDA / 'resumen_ejecucion.json').write_text(
    json.dumps(resumen, ensure_ascii=False, indent=2), encoding='utf-8')
print('Análisis terminado. Resultados en:', SALIDA.name)
print('Archivos generados:', len(list(SALIDA.iterdir())))

# %% [markdown]
# ## 9. Del primer análisis al artículo
# Para avanzar, definan una pregunta y una contribución concreta desde Educación
# Inicial: por ejemplo, persistencia de desigualdades en vocabulario asociadas a
# recursos de lectura y relaciones familiares. Los ítems aquí elegidos son ilustrativos;
# su selección sustantiva debe justificarse y la novedad requiere revisar literatura.
#
# Antes del análisis principal faltan: resolver la ponderación longitudinal;
# estudiar la pérdida de seguimiento; evaluar comparabilidad y pisos/techos de TVIP;
# definir covariables socioeconómicas con su codificación correcta; y especificar
# validación y análisis de sensibilidad. En esta primera versión no se incorpora
# ingreso del hogar porque sus códigos especiales requieren revisión adicional.
# Una regresión predictiva no reemplaza esos pasos ni garantiza publicación Q1.
#
# **Fuentes oficiales y documentación técnica** (consultadas el 10 de septiembre de 2026):
# - [ELPI 2012: manual de la base](https://observatorio.ministeriodesarrollosocial.gob.cl/storage/docs/elpi/2012/Manual_Usuario_Base_de_Datos_ELPI_2012.pdf).
# - [ELPI 2012: cuestionario cuidador principal](https://observatorio.ministeriodesarrollosocial.gob.cl/storage/docs/elpi/2012/Cuestionario_ELPI_2012_Cuidador_Principal.pdf).
# - [ELPI 2024: uso de bases](https://bid-ckan.ministeriodesarrollosocial.gob.cl/dataset/37e0deca-2a33-455b-a08a-a2c937af95a5/resource/aa515943-0e80-460a-b3f4-9da92c7306e0/download/uso-de-base-de-datos-elpi-2024.pdf).
# - [ELPI 2024: metodología](https://bid-ckan.ministeriodesarrollosocial.gob.cl/dataset/metodologia-elpi-2024).
# - Libro de códigos 2024 incluido en el paquete; las URL y hashes de las bases
#   están en `fuentes_y_verificacion.json`.
# - [pandas: read_stata](https://pandas.pydata.org/docs/reference/api/pandas.read_stata.html),
#   [merge y validación](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.merge.html).
# - [scikit-learn: evitar fuga de información](https://scikit-learn.org/stable/common_pitfalls.html).
# - [Google Colab](https://research.google.com/colaboratory/faq.html).
