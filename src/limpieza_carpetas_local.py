import logging
from src import config

logger = logging.getLogger('etl_vrysur.limpieza_carpetas_local')

def limpiar_carpetas_locales() -> None:
    """
    Limpia las carpetas de staging, unificados, procesados antes del ETL.
    Asume que el orquestador ya garantizó la existencia de las rutas.
    Levanta error si falla un la limpieza de alguna carpeta
    """
    rutas_a_limpiar = [
        config.RUTA_STAGING,
        config.RUTA_UNIFICADOS,
        config.RUTA_PROCESADOS
    ]

    for ruta in rutas_a_limpiar:
        archivos_borrados = 0
        try:
            for archivo in ruta.iterdir():
                if archivo.is_file():
                    archivo.unlink()
                    archivos_borrados += 1
                    
            logger.info(f"Limpieza en '{ruta.name}': {archivos_borrados} archivos eliminados.")
            
        except Exception as e:
            logger.critical(f"Fallo de I/O al limpiar el directorio '{ruta.name}'.", exc_info=True)
            raise
