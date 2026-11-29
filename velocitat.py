import re
from typing import Optional
import numpy as np
import pandas as pd
from models import ResumLote

#----------------------------------------------------------------------------------------------- 

  #FUNCIO 4: Helper Per extreure el nom del producte del nom
  # del fitxer per crear/ en carpeta de nom de producte 
  
#----------------------------------------------------------------------------------------------
    
def extreure_producte(filename: str) -> str:
    # busquem 5 lletres seguides amb regex de entre _ o espai, 
    tokens = re.findall(r'(?:^|_|\s)([A-Za-z]{5,})(?=_|\s|$)', filename)
    if not tokens:
        return "DESCONEGUT"
    # El més llarg i les primeres 7 lletres -> RUPATADINA i RUPATADINE = RUPATAD
    producto = max(tokens, key=len)
    return producto[:7].upper()


def extreure_numero_ot(filename: str) -> Optional[str]:
    nom_sense_extensio = re.sub(r'\.csv$', '', filename, flags=re.IGNORECASE)
    match = re.search(
        r'_(\d{6,})_P1_$',
        nom_sense_extensio,
        flags=re.IGNORECASE,
    )
    return match.group(1) if match else None

#---------------------------------------------------------------------------------------------

#FUNCIO 6: Processa un CSV i retorna el dataframe amb les velocitats calculades.
#La capcalera i el guardat es fan despres, en una funcio independent.

#---------------------------------------------------------------------------------------------

def crear_dataframe_velocitat(df: pd.DataFrame):
    
    #---Amb pandas readcsv llegim i tractem el csv si l hem pogut obrir i trobar capçaler
    
    df.columns = [c.strip() for c in df.columns]  #amb strip() eliminem espais en blanc a les capçaleres en bucle desde c=1 fins a len(df.columns)

    # Cal apartar la fila ID=E abans de validar les dates, per evitar que
    # desaparegui quan no tingui una data utilitzable com les files de produccio.
    col_id = next((c for c in df.columns if str(c).strip().casefold() == 'id'), None)
    fila_especial = None
    
    # Si hi ha una fila amb ID=E,  esla fila especial, la separem del dataframe
    # principal i la guardem a part, que representa ques e la fila dels promitjos 
    
    if col_id is not None:
        es_fila_e = df[col_id].astype('string').str.strip().str.casefold().eq('e') # treballem en minuscules per evitar errors
        if es_fila_e.sum() > 1:
            raise ValueError("S'ha trobat mes d'una fila amb E a la columna ID.") # En teoria n hi ha nomes una
        if es_fila_e.any():
    # SI s ha trobat la fila especial, la separem del dataframe principal i la guardem a part
            fila_especial = df.loc[es_fila_e].iloc[0].copy()
            df = df.loc[~es_fila_e].copy()
    # Aqui comencem  amirar el tema del borrat de les columnes buides        
    # Fem servir noms de columna per  en minúscules per evitar errors de majúscules/minúscules.
    noms_cols = [str(c).casefold() for c in df.columns]
    #Busquem la columna de pes per eliminar les columnes buides a partir d ella, 
    # si no hi es no eliminem res
    idx_peso = next(
        (i for i, nom in enumerate(noms_cols) if nom == 'peso'),
        None,
    ) 
    #Pels limits individuals, busquem la ultima columna que comenci amb 'limite individual' 
    idx_limits_individuals = [
        i for i, nom in enumerate(noms_cols)
        if nom == 'limite individual' or nom.startswith('limite individual.')
    ]
    # Si hi ha alguna columna de límits individuals, agafem l'índex de la última; si no, None.  
    idx_ultim_limite = (
        idx_limits_individuals[-1] if idx_limits_individuals else None
    )
    # Agafem les columnes necesaries per el calcul de velocitats
    col_fecha = [c for c in df.columns if 'Fecha' in c][0]
    col_hora = [c for c in df.columns if 'Hora' in c or 'Tiempo' in c][0]
    col_prod = [c for c in df.columns if 'Prod' in c][0]
    
        #Psem la columna de dates de string a datetime per poder calcular

# data a datetime barrejant el format de la data i hora per defecte es %d.%m.%Y %H:%M:%S
    fecha_hora = df[col_fecha].astype(str) + ' ' + df[col_hora].astype(str)
    df['datetime'] = pd.to_datetime(
        fecha_hora,
        format='%d.%m.%Y %H:%M:%S',
        errors='coerce',
        dayfirst=True,
    )
    # Si hi ha dates que no s'han pogut convertir amb el format específicat, provem amb el format europeu per defecte.
    fechas_no_convertides = df['datetime'].isna()
    if fechas_no_convertides.any():
        df.loc[fechas_no_convertides, 'datetime'] = pd.to_datetime(
            fecha_hora.loc[fechas_no_convertides],
            dayfirst=True,
            errors='coerce',
        )
    # Eliminem les files amb dates no vàlides i ordenem el dataframe per data i hora.
    df = df.dropna(subset=['datetime']).sort_values('datetime').reset_index(drop=True)
   #Comprobem les columnes desde pes finsla de limit per saber di estan buides
   #Comprobem columna a columna, si la columna esta completamen buida omplim el vector columnes a eliminar
    if idx_peso is not None:
        columnes_a_eliminar = []
        for columna in df.columns[idx_peso:]:
            # NUEVO: datetime debe conservarse aunque el dataframe quede vacío.
            if columna == 'datetime':
                continue
            text = df[columna].astype('string').str.strip()
            es_buit = text.isna() | text.eq('') # condicio llarga de string
            valors_numerics = pd.to_numeric( 
                text.str.replace(',', '.', regex=False),
                errors='coerce',
            )
            es_zero = valors_numerics.eq(0).fillna(False)# condicio  llarga numerica de 0
            if (es_buit | es_zero).all(): # condicio de columna buida (numerica i de string simplificades en les linees anteriors)
                columnes_a_eliminar.append(columna) #despres de la comprobacio si cumpleix afegim al vectro
        df = df.drop(columns=columnes_a_eliminar) #ELiminem les columnes NOMES buidwa

    # produccio a numeric - amb coma europaea tambe
    df[col_prod] = pd.to_numeric(df[col_prod].astype(str).str.replace(',', '.'), errors='coerce')

    # --- Fem les diferencies amb la cel.la anterior ---
    df['diff_prod'] = df[col_prod].diff()*1000
    df['diff_seg'] = df['datetime'].diff().dt.total_seconds()
    
    #-----creem les columnes de velocitat i velocitat_pzas_h amb valors nans
    df['Velocitat_comp_seg'] = np.nan
    df['Velocitat_comp_h'] = np.nan
    
    #-Concio d us de les diferencies per calcular la velocitat i velocitat_pzas_h
    mask = (df['diff_seg'] != 0) & df['diff_seg'].notna() & df['diff_prod'].notna()
    
    #---Calculem la velocitat i velocitat_pzas_h amb les condicions de la mascara
    df.loc[mask, 'Velocitat_comp_seg'] = df.loc[mask, 'diff_prod'] / df.loc[mask, 'diff_seg']
    df.loc[mask, 'Velocitat_comp_h'] = (df.loc[mask, 'diff_prod'].abs()) / (df.loc[mask, 'diff_seg'] / 3600)

    #  l Albert demana aixo: la primera fila no te diferencia anterior, per tant rep les velocitats
    # calculades a la segona fila i no queda amb els camps buits.
    if len(df) > 1:
        df.loc[df.index[0], 'Velocitat_comp_seg'] = df.loc[df.index[1], 'Velocitat_comp_seg']
        df.loc[df.index[0], 'Velocitat_comp_h'] = df.loc[df.index[1], 'Velocitat_comp_h']

    # Arrodonim les dues columnes de velocitat a dues xifres decimals.
    df[['Velocitat_comp_seg']] = df[['Velocitat_comp_seg']].round(2)
    df[['Velocitat_comp_h']] = df[['Velocitat_comp_h']].round(0)
    
    # Eliminem les columnes temporals abans d'afegir la fila especial E, que no les utilitza.
    df = df.drop(columns=['datetime', 'diff_prod', 'diff_seg'])

    # La fila especial E te calculat com a promitg la velocitat de totes les velocitats del dataframe
    if fila_especial is not None:
        fila_especial = fila_especial.reindex(df.columns)
        fila_especial['Velocitat_comp_seg'] = round(df['Velocitat_comp_seg'].mean(), 2)
        fila_especial['Velocitat_comp_h'] = round(df['Velocitat_comp_h'].mean(),0)
        
    # ATENCIOOO: retornem la fila E separada perquè només es gestioni una vegada en desar.
    return df, fila_especial

#----------------------------------------------------------------------------------------------------------------

# Funcio 10: Crea resum amb les dades extretes

#--------------------------------------------------------------------------------------------------------------------

def resumir_lot(df: pd.DataFrame, fila_especial, nombre_archivo: str) -> ResumLote:
    """A partir del df ya calculado, crea el resumen de 1 fila para SQLite."""
    col_fecha = next((c for c in df.columns if 'Fecha' in c), None)
    col_hora = next((c for c in df.columns if 'Hora' in c or 'Tiempo' in c), None)
    col_prod = next((c for c in df.columns if 'Prod' in c), None)
    fecha_inicio = fecha_fin = None
    tiempo_total = None
    prod_total = None
    if col_fecha and col_hora:
        fh = pd.to_datetime(df[col_fecha].astype(str) + ' ' + df[col_hora].astype(str), dayfirst=True, errors='coerce')
        fecha_inicio = fh.min()
        fecha_fin = fh.max()
        if pd.notna(fecha_inicio) and pd.notna(fecha_fin):
            tiempo_total = round((fecha_fin - fecha_inicio).total_seconds() / 60.0, 2)
    if col_prod:
        prod = pd.to_numeric(df[col_prod].astype(str).str.replace(',', '.'), errors='coerce')
        prod_total = float(prod.max() - prod.min()) if prod.notna().any() else None
    return ResumLote(
        lote=nombre_archivo,
        producto=extreure_producte(nombre_archivo),
        numero_ot=extreure_numero_ot(nombre_archivo),
        fecha_inicio=fecha_inicio.to_pydatetime() if pd.notna(fecha_inicio) else None,
        fecha_fin=fecha_fin.to_pydatetime() if pd.notna(fecha_fin) else None,
        tiempo_total_min=tiempo_total,
        produccion_total=prod_total,
        prom_velocitat_seg=round(float(df['Velocitat_comp_seg'].mean()), 2) if 'Velocitat_comp_seg' in df.columns else None,
        prom_velocitat_h=round(float(df['Velocitat_comp_h'].mean()), 0) if 'Velocitat_comp_h' in df.columns else None,
        archivo_origen=nombre_archivo,
        num_registros=len(df),
    )