import os
import sys
import json
import logging
from pathlib import Path
from dotenv import load_dotenv


logger = logging.getLogger('etl_vrysur.config')


# ENCODING Y SEPARADOR
ENCODING = 'cp1252'
SEPARADOR = ';'


# RUTAS
DIRECTORIO_ACTUAL = Path(__file__).resolve().parent
DIRECTORIO_RAIZ = DIRECTORIO_ACTUAL.parent

RUTA_LOGS = DIRECTORIO_RAIZ / 'logs'

RUTA_STAGING = DIRECTORIO_RAIZ / 'data' / 'staging'
RUTA_INCOMPLETOS = DIRECTORIO_RAIZ / 'data' / 'observados' / 'incompletos'
RUTA_CORRELATIVO_REINICIADO = DIRECTORIO_RAIZ / 'data' / 'observados' / 'correlativo'
RUTA_UNIFICADOS = DIRECTORIO_RAIZ / 'data' / 'unificados'
RUTA_PROCESADOS = DIRECTORIO_RAIZ / 'data' / 'procesados'

RUTA_JSON_CLIENTES = DIRECTORIO_RAIZ / 'clientes.json'

RUTA_DATA_DEMO = DIRECTORIO_RAIZ / 'data_demo'


#CARGA DOTENV
dotenv_path = DIRECTORIO_RAIZ / '.env'
load_dotenv(dotenv_path=dotenv_path)

FTP_HOST = os.getenv("FTP_HOST")
FTP_USER = os.getenv("FTP_USER")
FTP_PASS = os.getenv("FTP_PASS")

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

if not all([FTP_HOST, FTP_USER, FTP_PASS, TELEGRAM_TOKEN, TELEGRAM_CHAT_ID]):
    logger.critical("FATAL: Faltan variables de entorno esenciales. Verifica el archivo .env. Abortando ETL.")
    sys.exit(1)



# CARGA DEL ARCHIVO JSON CLIENTES
CLIENTES = {}

def cargar_clientes():
    global CLIENTES
    try:
        with open(RUTA_JSON_CLIENTES, 'r', encoding='utf-8') as f:
        # ===== Validación para rutas relativas del MODO DEMO =====
            datos_crudos = json.load(f)
        
        for prefijo, info in datos_crudos.items():
            ruta_hist_cruda = Path(info["ruta_historicos"])
            bandeja_ent_cruda = Path(info["bandeja_entrada"])
            
            CLIENTES[prefijo] = {
                "nombre": info["nombre"],
                "ruta_historicos": ruta_hist_cruda if ruta_hist_cruda.is_absolute() else DIRECTORIO_RAIZ / ruta_hist_cruda,
                "bandeja_entrada": bandeja_ent_cruda if bandeja_ent_cruda.is_absolute() else DIRECTORIO_RAIZ / bandeja_ent_cruda
            }
        # =========================================================
        logger.info("Diccionario de clientes cargado en memoria exitosamente.")
    except FileNotFoundError:
        logger.critical(f"FATAL: No se encontró el archivo de clientes: {RUTA_JSON_CLIENTES}.")
        sys.exit(1)
    except json.JSONDecodeError as e:
        logger.critical(f"FATAL: Archivo JSON corrupto o con errores de sintaxis: {RUTA_JSON_CLIENTES}.", exc_info=True)
        sys.exit(1)
    
