"""
1. Importar logging, importar config y los demás módulos de la carpeta src (extraccion, transformacion, carga).

2. crear_validar_carpetas() que itera sobre las rutas del config y crea físicamente todas las carpetas de un solo golpe, incluyendo la carpeta logs/.

3. Configuración de Loggers: Configurar el logger padre "etl_vrysur" conectándole el FileHandler y el StreamHandler. Luego, instanciar el logger del orquestador con logger = logging.getLogger("etl_vrysur.main").

4. Marca de Inicio: Emitir el primer log del orquestador: logger.info("INICIO FLUJO - {DIA}.")

5. Carga de Datos Iniciales: Llamar a la función config.cargar_clientes() para poblar el diccionario en la memoria.

6. Validación de Seguridad: Ejecutar la revisión de la carpeta observados.
- Si se encuentran archivos: emitir logger.critical("Archivos pendientes en observados. Enviando alerta a Telegram y abortando ejecución.") y detener el sistema.
- Si la carpeta está limpia, el orquestador emite un simple logger.info("Validación de observados superada.")).

7. Limpieza: Ejecutar la función que vacía las carpetas temporales con el modulo limpieza_carpetas_local() (staging, unificados, procesados). Al terminar, emitir: logger.info("Carpetas de trabajo temporal limpiadas con éxito.")

9. Hito de Extracción: Emitir logger.info("Iniciando fase: Extracción de comprobantes.") y ejecutar la función del módulo extraccion.py (los detalles de la descarga serán logueados por el submódulo etl_vrysur.extraccion).

9. Hito de Transformación: Emitir logger.info("Iniciando fase: Transformación") y ejecutar la función del módulo filtrado.py, manejo_de_observados(), unificacion(), y separacion_por_fechas()

10. Hito de Carga: Emitir logger.info("Iniciando fase: Carga") y ejecutar la función del módulo carga.py

11. Marca de Fin: logger.info("FIN ETL")
"""


import sys
import logging
import shutil
from datetime import datetime
from pathlib import Path

from src import config
from src import notificacion_telegram
from src import limpieza_carpetas_local
from src import extraccion
from src import filtrado
from src import manejo_observados
from src import unificacion
from src import separacion_por_fechas
from src import carga



def crear_validar_carpetas():
    rutas_necesarias = [
        config.RUTA_LOGS,
        config.RUTA_STAGING,
        config.RUTA_INCOMPLETOS,
        config.RUTA_CORRELATIVO_REINICIADO,
        config.RUTA_UNIFICADOS,
        config.RUTA_PROCESADOS
    ]

    for ruta in rutas_necesarias:
        ruta.mkdir(parents=True, exist_ok=True)



def copiar_data_demo_a_staging(logger):
    if not config.RUTA_DATA_DEMO.exists():
        logger.critical(f"FATAL: Directorio demo no existe: {config.RUTA_DATA_DEMO}")
        sys.exit(1)
    
    archivos_demo = list(config.RUTA_DATA_DEMO.glob('*.csv'))

    if not archivos_demo:
        logger.critical(f"FATAL: La carpeta {config.RUTA_DATA_DEMO} está vacía. Imposible simular ETL.")
        sys.exit(1)

    for path_csv in archivos_demo:
        ruta_destino = config.RUTA_STAGING / path_csv.name

        shutil.copy(path_csv, ruta_destino)
    
    logger.info(f"Modo DEMO: Se inyectaron {len(archivos_demo)} archivos en staging exitosamente.")



def configurar_loggers() -> logging.Logger:
    # 3. Configuración de Loggers
    logger_padre = logging.getLogger("etl_vrysur")
    logger_padre.setLevel(logging.INFO)
    formatter = logging.Formatter('%(asctime)s | %(name)-34s | %(levelname)-8s | %(message)s')

    ch = logging.StreamHandler(sys.stdout)
    ch.setFormatter(formatter)

    mes_actual = datetime.now().strftime("%Y_%m")
    log_file = config.RUTA_LOGS / f"etl_vrysur_{mes_actual}.log"
    fh = logging.FileHandler(log_file, encoding='utf-8')
    fh.setFormatter(formatter)

    logger_padre.addHandler(ch)
    logger_padre.addHandler(fh)

    return logging.getLogger("etl_vrysur.main")



def validar_observados_antes_de_etl(logger: logging.Logger):
    rutas = [
        config.RUTA_INCOMPLETOS,
        config.RUTA_CORRELATIVO_REINICIADO,
    ]
    
    archivos_pendientes = 0
    for ruta in rutas:
        if ruta.exists():
            archivos_pendientes += sum(1 for f in ruta.iterdir() if f.is_file())
            
    if archivos_pendientes > 0:
        msj = "Archivos pendientes en observados. Enviando alerta a Telegram. Abortando ETL..."
        logger.critical(msj)
        notificacion_telegram.notificar_telegram(msj)
        sys.exit(1)
        
    logger.info("Validación de observados superada.")




def main():
    crear_validar_carpetas()
    logger = configurar_loggers()

    try:
        dia_actual = datetime.now().strftime("%Y-%m-%d")
        logger.info(f"===============  I N I C I O   E T L - {dia_actual}  ===============")

        config.cargar_clientes()

        validar_observados_antes_de_etl(logger)

        # Limpieza
        limpieza_carpetas_local.limpiar_carpetas_locales()
        logger.info("Carpetas del proyecto limpiadas con éxito.")

        # Extracción
        if config.FTP_USER != 'usuario_demo': # Validación para saltar extracción en MODO DEMO.
            logger.info("Iniciando fase: EXTRACCIÓN")
            extraccion.descargar_comprobantes_ftp(config.RUTA_STAGING)
        else:
            logger.warning("Modo DEMO detectado. Omitiendo conexión FTPS/FTP.")
            copiar_data_demo_a_staging(logger)

        # Transformación
        logger.info("Iniciando fase: TRANSFORMACIÓN")
        filtrado.ejecutar_filtrado()
        manejo_observados.manejo_observados()
        unificacion.ejecutar_unificacion(config.RUTA_STAGING,
                                        config.RUTA_UNIFICADOS,
                                        config.ENCODING,
                                        config.SEPARADOR)
        separacion_por_fechas.ejecutar_separacion(config.RUTA_UNIFICADOS)

        # Carga
        logger.info("Iniciando fase: CARGA")
        carga.ejecutar_carga()

        # Fin
        logger.info("===============  F I N   E T L  ===============")
        sys.exit(0)

    except Exception as e:
        logger.critical("Fallo en la orquestación del ETL.", exc_info=True)
        notificacion_telegram.notificar_telegram(f"🚨 Fallo en la orquestación del ETL. Error: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()