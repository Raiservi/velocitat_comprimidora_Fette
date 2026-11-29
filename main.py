
from config import RUTA_DB
from database import Database
from procesador import ProcesadorLotes
from main_window import MainWindow

def main():
    db = Database(RUTA_DB)
    db.crear_tablas()  
    procesador = ProcesadorLotes(db)
    app = MainWindow(procesador)
    app.run()

if __name__ == "__main__":
    main()