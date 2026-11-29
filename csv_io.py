# IO DE CSV: leer y escribir archivos. No sabe nada de tkinter ni de SQLite.
import glob
import os
import shutil
from pathlib import Path
import pandas as pd
from config import NOM_CARPETA_CSV_ERROR, SUFIX_FITXER_SORTIDA
from velocitat import extreure_producte
#------------------------------------------------------------------------------------------------

#FUNCIO 1: Crea el vector de arxius csv que compleixen amb la consicio del filte
#la busqueda es fa dins del directori i subdirctoris amb el comodin **

#------------------------------------------------------------------------------------------------
def crear_vector_arxius(directori, filtre):
    directori = Path(directori)                  # creem directori com a objecte path
    filtre_net = filtre.replace("*", "") #per seguretat netegem el filtre de * si hi ha
    patro = os.path.join(directori, "**", f"*{filtre_net}*") # afegim el comodi ** per buscar dins de subdirectoris
    arxius = glob.glob(patro, recursive=True)  # arxius que contenen el filtre i que son csv dins del directori i subdirectoris
    vector = []                                 # array on carregarem tots els paths del csv que cumplexin
    for f in arxius:                            #carrega a traves de bucle dels pats
        p = Path(f)
        if (
            p.is_file()
            and p.suffix.lower() == ".csv"
            and "_v.csv" not in p.name
            and not any(part.casefold() == "csv_error" for part in p.parts)
        ): #es tene que complir les tres codicins
            if filtre_net.lower() in p.name.lower(): #revisar aquesta condicio
                vector.append(str(p))
    return vector
 # el if es per torar a procesar els arxius que ja tenen _v.csv i no es volen tornar a processar
 
 #-------------------------------------------------------------------------------------------

# FUNCIO 2: Helper comprova codificacio si es pot llegir el csv i busca caçaleres, NO guarda i NO borra
#es comproven nomes dos codificacions per si estan barrejades, utf-8 i latin1
#retorna la posicio de la capcalera, l'encoding i totes les linies anteriors
# a la taula per conservar-les tal com apareixen al CSV (incloses les linies buides)
#modificacio en la capçalera que es busca FEtte 2200 te hora te 'Tiempo' no 'Hora'

#------------------------------------------------------------------------------------------

def trobar_capcalera_i_encoding(ruta_csv):
     #Nomes provem dos codificacions per si estan barrejades
    for enc in ('utf-8', 'latin1'): #les posibles codificacions del csv
        #canvien de fer-ho en if a fer-nho en bcule, com hi ha mes comprovacions el if seia massa llarg dintre hi posem el Try per que si funciona   itf-8 
        # ja no s executa el latin1
        try:
            with open(ruta_csv, 'r', encoding=enc, newline='') as f:
                linies_superiors = []
                for i, line in enumerate(f):
                    l = line.lower() # passem tot a minúscules
                    if 'fecha' in l and ('hora' in l or 'tiempo' in l): #Busquem la capçalera que conté "Fecha" i "Hora" o "Tiempo"
                        return i, enc, linies_superiors
                    # Guardem el bloc original complet abans de les columnes,
                    # incloent-hi la fila buida que pot haver-hi al final.
                    linies_superiors.append(line)
        except UnicodeDecodeError:
            continue

    raise ValueError("No capçalera Fecha/Hora o Fecha/Tiempo")

#-----------------------------------------------------------------------------------------------

#FUNCIO 3 : Helper Obrir el csv de forma segura
#per defecte el separador es ; i el decimal es , i el encoding es el que s ha detectat
# amb la funcio trobar_capcalera_i_encoding

#----------------------------------------------------------------------------------------------

def llegir_csv_segur(ruta_csv, linia_cap, encoding_detectat, nrows=None):
    
    return pd.read_csv(ruta_csv, skiprows=linia_cap, sep=';', decimal=',',
                       encoding=encoding_detectat, engine='python', nrows=nrows)
    
 
#--------------------------------------------------------------------------------------------

# FUNCIO 5: Helper Funcio per modificar el nom de l arxius a _P1_v.si s ha afegit la velocitat
#i guardarlo en el directori de sortida escollit o en el mateix directori si no s ha escollit cap directori de sortida
#Fem servir directori d entrada perque si hi han subdirectoris es guardi en el mateix subdirectori i no es barregin els noms

#--------------------------------------------------------------------------------------------

def get_nom_sortida(ruta_csv, dir_sortida=None, directori_entrada=None):
    p = Path(ruta_csv)  # extreu nom del path

    if p.suffix.lower() != ".csv": #comprovem extesio csv
        return None
    nou_nom = p.stem + SUFIX_FITXER_SORTIDA + ".csv"  # posa el sufix al nom de sortida

    # Si s ha triat una carpeta de sortida, hi guardem el resultat con objecte path.
    #A mes afegim la carpeta del producte a la ccarpeta de sortida
    if dir_sortida:
        carpeta_sortida = Path(dir_sortida) / extreure_producte(p.stem)
        # Conservem les subcarpetes d origen per evitar xocs de noms si hi han subcarpetes amb el mateix nom de fitxer. 
        if directori_entrada:
            ruta_relativa = p.relative_to(Path(directori_entrada)) # guradem la ruta relativa del directori d entrada per poder crear subcarpetes dins de la carpeta de sortida
            carpeta_sortida /= ruta_relativa.parent
        return carpeta_sortida / nou_nom
    else:
        # Si no hi ha carpeta de sortida, el desem al costat de l original.
        return p.with_name(nou_nom)
    
#----------------------------------------------------------------------------------------------

#FUNCIO 6: Helper Funcio per copiar un csv que ha donat error 
# a una carpeta csv_error dins del directori de sortida o dins del directori d entrada

#---------------------------------------------------------------------------------------------

def guardar_csv_error(ruta_csv, dir_sortida=None, directori_entrada=None):
    
    ruta_origen = Path(ruta_csv)
    directori_base = dir_sortida or directori_entrada or ruta_origen.parent
    carpeta_error = Path(directori_base) / NOM_CARPETA_CSV_ERROR # afegim la carpeta per als CSV amb error
    carpeta_error.mkdir(parents=True, exist_ok=True) # Crear carpeta per a fitxers d'error

    ruta_error = carpeta_error / f"{ruta_origen.stem}_error{ruta_origen.suffix}" # constr
    numero = 2 # renombrar si ja existeix un arxiu amb el mateix nom
    while ruta_error.exists(): #revisar bucle crec innecesari
        ruta_error = carpeta_error / (
            f"{ruta_origen.stem}_error_{numero}{ruta_origen.suffix}"
        )
        numero += 1

    shutil.copy2(ruta_origen, ruta_error)
    return ruta_error
    
 #------------------------------------------------------------------------------------------------

#FUNCIO 7: Construucio del nou csv : Afegeix el bloc original de capcalera al dataframe 
#Les linies es copien del fitxer d'origen; aixi tambe es conserva la fila buida.

#------------------------------------------------------------------------------------------------

def afegir_encapcalament_i_guardar(
    df, linies_encapcalament, ruta_csv, encoding_detectat,
    dir_sortida=None, directori_entrada=None, fila_especial=None,
):
    # Calculem el nom i la ubicacio del fitxer de sortida.
    ruta_nova = get_nom_sortida(
        ruta_csv,
        dir_sortida=dir_sortida,
        directori_entrada=directori_entrada,
    )
    if ruta_nova is None:
        raise ValueError("La ruta d'entrada ha de ser un fitxer CSV.")

    # Creem les carpetes de sortida que encara no existeixin.
    ruta_nova.parent.mkdir(parents=True, exist_ok=True)

    # NOU: desem la fila E separada, sense tornar-la a cercar dins del dataframe.
    with open(ruta_nova, 'w', encoding=encoding_detectat, newline='') as fitxer_sortida:
        fitxer_sortida.writelines(linies_encapcalament)
        df.to_csv(fitxer_sortida, index=False, sep=';', decimal=',')
        if fila_especial is not None:
            fitxer_sortida.write('\n')
            fila_especial.to_frame().T.to_csv(
                fitxer_sortida,
                index=False,
                header=True,
                sep=';',
                decimal=',',
            )
    return ruta_nova
       