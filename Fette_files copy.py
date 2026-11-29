#=============================================================================================
#=============================================================================================

#App per modificar els arxius excel de les Fettes afegin una columna de velocitat i calculant-la

#Versio: 1.11

#Data:17/10/26

#Aut: Ramon Servitje

#==============================================================================================
#==============================================================================================

#--------------------------------------------------------------------------------------------------

#Llibreries

#--------------------------------------------------------------------------------------------------
import os
import glob
import re #per buscar el nom del producte amb regex
import shutil #per copiar els arxius que han donat error a una carpeta csv_error
from pathlib import Path
import pandas as pd
import numpy as np
import tkinter as tk
from tkinter import filedialog, messagebox

#------------------------------------------------------------------------------------------------
# CONFIGURACIO: valors per defecte i noms de carpetes/fitxers
# Els directoris escollits per l'usuari a la finestra continuen sent variables.
#------------------------------------------------------------------------------------------------
DIRECTORI_ENTRADA_PER_DEFECTE = Path(r"C:\Proves Albert")
FILTRE_CSV_PER_DEFECTE = "_P1_.csv"
NOM_CARPETA_CSV_ERROR = "csv_error"
SUFIX_FITXER_SORTIDA = "_v"
NOM_FITXER_ICONA = "favicon.ico"





    
 

#-----------------------------------------------------------------------------------------------------------------

#FUNCIO 8: Gestio de les finestres i control del flux del programa

#-----------------------------------------------------------------------------------------------------

def main_gui():
    root = tk.Tk() #--crea i disenya finestra inicial------------
    root.title("Càlcul de velocitats Fette")#--Titol de la finestra
    root.geometry("380x280") #-Tamany de la finestra
    root.resizable(False, False) #-modificacio de tamany de la finestra desactivada
    ruta_icono = Path(__file__).resolve().parent / NOM_FITXER_ICONA # ruta relativa de la icona de la finestra
    if ruta_icono.exists():
        root.iconbitmap(str(ruta_icono))# -favicon de la finestra
    
    # Input box per seleccionar direcctori de entrada, 
    tk.Label(root, text="Directori on hi ha els arxius:").pack(anchor="w", padx=10, pady=(15,2))
    frame_path = tk.Frame(root)
    frame_path.pack(fill="x", padx=10)
    entry_path = tk.Entry(frame_path, width=30)
    entry_path.pack(side="left", fill="x", expand=True)
    def triar_directori_entrada():
        dir_sel_entr = filedialog.askdirectory(title="Selecciona directori d´entrada on hi ha els CSV")
        if dir_sel_entr:
            entry_path.delete(0, tk.END)
            entry_path.insert(0, dir_sel_entr)
    tk.Button(frame_path, text="Seleccionar", command=triar_directori_entrada).pack(side="left", padx=5)
    
    # Input box per seleccionar direcctori de sortida, si es deixa buit es guardara en el mateix directori
    tk.Label(root, text="Directori de sortida (buit = mateixa carpeta):").pack(anchor="w", padx=10, pady=(10,2))
    frame_sortida = tk.Frame(root)
    frame_sortida.pack(fill="x", padx=10)
    entry_sortida = tk.Entry(frame_sortida, width=35)
    entry_sortida.pack(side="left", fill="x", expand=True)
    def triar_directori_sortida():
        dir_sel = filedialog.askdirectory(title="Selecciona directori de SORTIDA")
        if dir_sel:
            entry_sortida.delete(0, tk.END)
            entry_sortida.insert(0, dir_sel)
    tk.Button(frame_sortida, text="Seleccionar", command=triar_directori_sortida).pack(side="left", padx=5)
    #Directori de sortida per defecte esta fet pe programacio.
    # si es volgues posar un altre per defecte seria:
    #entry_sortida.insert(0, r"C:\Dir per defecte diferent al d entrada")
    
    # Input box per seleccionar el filtr del csv, per defecte 
    tk.Label(root, text="Filtre dels csv:").pack(anchor="w", padx=10, pady=(15,2))
    frame_ext = tk.Frame(root)
    frame_ext.pack(fill="x", padx=12)
    entry_ext = tk.Entry(frame_ext, width=35)
    entry_ext.insert(0, FILTRE_CSV_PER_DEFECTE)
    entry_ext.pack(side="left")
    #Directori der defecte d entrada
    entry_path.insert(0, str(DIRECTORI_ENTRADA_PER_DEFECTE))
    
    #----S executa al apretar el boto verd d execucio; es el fluxe d execucio del programa
    def accio_ok():
        directori = entry_path.get().strip() #agafem el directori d entrada del input box
        filtre = entry_ext.get().strip() or FILTRE_CSV_PER_DEFECTE # agafem el filtre indicat o el valor per defecte
        dir_sortida = entry_sortida.get().strip() or None  #si es None per programacio agafa el d entrad
        if not directori or not Path(directori).exists(): #aquet es el d entrda que te que estar selcecionat si o si
            messagebox.showerror("Error", "Has de seleccionar un directori vàlid", parent=root)
            return
        root.withdraw() # Amaguem la finestra principal mentre es processa
        finestra_tancada = False
        try:
            vector = crear_vector_arxius(directori, filtre) #creem el vector amb els arxius que compleixen amb el filtre

            if not vector:
                messagebox.showwarning(
                    "Cap arxiu",
                    f"No s'ha trobat cap arxiu amb el filtre '{filtre}' a:\n{directori}",
                    parent=root,
                )
                return

            messagebox.showinfo(
                "Arxius trobats",
                f"S'han trobat {len(vector)} arxius amb l'extensió '{filtre}'.\n\n"
                "Clica OK per continuar amb el càlcul de velocitat.",
                parent=root,
            )

            arxius_error = []
            ok_count = 0
            omesos_count = 0
            # Amb el bucle for recorrem el vector amb els arxius que compleixen amb el filtre i 
            #   cridem les funcions de lectura, calcul i guardat per separat
            for ruta in vector:
                desti = get_nom_sortida(
                    ruta,
                    dir_sortida,
                    directori_entrada=directori,
                )
                if desti and desti.exists():
                    omesos_count += 1
                    continue
                try:
                    linia_cap, encoding, linies_encapcalament = (
                        trobar_capcalera_i_encoding(ruta)
                    )
                    df, fila_especial = crear_dataframe_velocitat(
                        ruta,
                        linia_cap,
                        encoding,
                    )
                    afegir_encapcalament_i_guardar(
                        df,
                        linies_encapcalament,
                        ruta,
                        encoding,
                        dir_sortida=dir_sortida,
                        directori_entrada=directori,
                        fila_especial=fila_especial,
                    )
                    ok_count += 1
                except Exception as exc:
                    detall_error = (
                        f"{Path(ruta).name}: {type(exc).__name__}: {exc}"
                    )
                    try:
                        ruta_error = guardar_csv_error(
                            ruta,
                            dir_sortida=dir_sortida,
                            directori_entrada=directori,
                        )
                        detall_error += f" (CSV copiat a {ruta_error})"
                    except Exception as error_copia:
                        detall_error += (
                            f" (no s'ha pogut copiar a csv_error: "
                            f"{type(error_copia).__name__}: {error_copia})"
                        )
                    arxius_error.append(detall_error)

            detall_errors = arxius_error[:20]
            if len(arxius_error) > 20:
                detall_errors.append(f"... i {len(arxius_error) - 20} errors més")

            messagebox.showinfo(
                "Fet!!!!!!",
                f"CSV trobats: {len(vector)}\n"
                f"Processats correctament: {ok_count}\n"
                f"Omesos (ja tenien resultat): {omesos_count}\n"
                f"Errors: {len(arxius_error)}\n\n"
                + ("\n".join(detall_errors) if detall_errors else "Cap"),
                parent=root,
            )
            root.destroy()
            finestra_tancada = True
        except OSError as exc:
            root.deiconify()
            messagebox.showerror(
                "Error d'accés als fitxers",
                f"{type(exc).__name__}: {exc}",
                parent=root,
            )
        finally:
            if not finestra_tancada:
                root.deiconify()

    def accio_sortir():
        root.destroy()

    frame_botons = tk.Frame(root)
    frame_botons.pack(pady=20)
    #Al apretar aque boto executem accio_ok
    tk.Button(frame_botons, text="Processar", command=accio_ok, width=18, height=2, bg="#4CAF50", fg="white", font=("Arial", 10, "bold")).pack(side="left", padx=10)
    tk.Button(frame_botons, text="Sortir", command=accio_sortir, width=12, height=2, bg="#f44336", fg="white", font=("Arial", 10, "bold")).pack(side="left", padx=10)

    root.mainloop()

#Execucio d inici del programa si es executa directament l aprimera funcio que s executa es
# la funcio main_gui()

if __name__ == "__main__":
    main_gui()
