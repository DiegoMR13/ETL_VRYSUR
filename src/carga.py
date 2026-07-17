import shutil
import logging
from pathlib import Path
from src import config


logger = logging.getLogger('etl_vrysur.carga')



def crear_validar_bandejas(): # Función especialmente para el MODO DEMO.
    for _, info_cliente in config.CLIENTES.items():
        Path(info_cliente['bandeja_entrada']).mkdir(parents=True, exist_ok=True)
        Path(info_cliente['ruta_historicos']).mkdir(parents=True, exist_ok=True)



def limpiar_bandejas():
    """
    Vacía las bandejas de entrada.
    Registra en el log la cantidad exacta de archivos, asi sean 0.
    """
    for prefijo_cliente, info_cliente in config.CLIENTES.items():
        ruta_bandeja = Path(info_cliente['bandeja_entrada'])

        if not ruta_bandeja.exists():
            logger.warning(f"[{info_cliente['nombre']}] La ruta {ruta_bandeja} no existe. Omitiendo limpieza.")
            continue

        archivos = [f for f in ruta_bandeja.iterdir() if f.is_file()]
        cantidad = len(archivos)

        if cantidad == 0:
            logger.info(f"Limpieza bandeja [{info_cliente['nombre']}]: 0 archivos borrados.")
        else:
            logger.info(f"Limpieza bandeja [{info_cliente['nombre']}]: {cantidad} archivos borrados.")
            
            nombres = [f.name for f in archivos]
            logger.info(f"{nombres}")

            for archivo in archivos:
                try:
                    archivo.unlink()
                except Exception:
                    logger.error(f"Fallo I/O al borrar '{archivo.name}' en bandeja de {info_cliente['nombre']}.", exc_info=True)



def mover_a_bandejas():
    """
    Escanea la carpeta origen una sola vez.
    Identifica el cliente, mueve al histórico y copia a la bandeja.
    """
    contadores = {"exito": 0, "error": 0, "ignorados": 0}

    for archivo in config.RUTA_PROCESADOS.rglob("*.csv"):

        prefijo = archivo.stem[:6].upper()
        cliente = config.CLIENTES.get(prefijo)

        if not cliente:
            logger.warning(f"'{archivo.name}' (Prefijo '{prefijo}') no registrado en clientes.json.")
            contadores["ignorados"] += 1
            continue

        destino_historicos = Path(cliente['ruta_historicos']) / archivo.name
        destino_bandeja = Path(cliente['bandeja_entrada']) / archivo.name

        try:
            shutil.move(str(archivo), str(destino_historicos))
            shutil.copy2(str(destino_historicos), str(destino_bandeja))
            contadores["exito"] += 1

        except Exception as e:
            logger.error(f"Error I/O procesando '{archivo.name}' para {cliente['nombre']}.", exc_info=True)
            contadores["error"] += 1

    logger.info(f"Resumen de Carga: {contadores['exito']} procesados | {contadores['error']} errores | {contadores['ignorados']} ignorados.")


def ejecutar_carga():
    crear_validar_bandejas() # Función especialmente para el MODO DEMO.
    logger.info("Iniciando fase de limpieza de bandejas de entrada locales...")
    limpiar_bandejas()
    logger.info("Iniciando distribución hacia directorios históricos y bandejas receptoras...")
    mover_a_bandejas()


if __name__ == '__main__':
    config.cargar_clientes()
    ejecutar_carga()

