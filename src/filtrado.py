import logging
import pandas as pd
from src import config


logger = logging.getLogger('etl_vrysur.filtrado')


#==== LAS COLUMNAS 7 EN ADELANTE SE DESCARTARÁN MAS ADELANTE ====#
# def limpiarColumnas(ruta_staging):
#     """
#     Elimina las columnas 7, 8, 9.
#     """
#     todos_los_csv = list(ruta_staging.glob("*.csv"))
#     for file in todos_los_csv:
#         try:
#             df = pd.read_csv(file, encoding=config.ENCODING, sep=config.SEPARADOR)
#             df.drop(columns=df.columns[6:], inplace=True)

#             df.to_csv(file, sep=';', encoding='cp1252', index=False)
#         except Exception as e:
#             logger.error(f"Fallo aislado al limpiar columnas en '{file.name}'", exc_info=True)



def moverIncompletos(ruta_staging):
    """
    - Valida 2 criterios:
        1. Que la ultima línea de la columna 6 sea "Finalizado!"
        2. Atrapa el error ParserError.
    - Retorna una lista con los nombres de los archivos incompletos movidos.
    - RUTA_INCOMPLETOS, ENCODING_CSV, SEPARADOR_CSV importadas del módulo 
    """
    movidos_finalizado = []
    movidos_parser_error = []

    todos_los_csv = list(ruta_staging.glob("*.csv"))
    for file in todos_los_csv:
        # Criterio 1:
        try:
            df = pd.read_csv(file, encoding=config.ENCODING, sep=config.SEPARADOR)
            ultima_fila = str(df.iloc[-1, 5]).strip() # Convertir a string para evitar error por un Nan
            if ultima_fila != "Finalizado!":
                try:
                    config.RUTA_INCOMPLETOS.mkdir(exist_ok=True)
                    file.rename(config.RUTA_INCOMPLETOS / file.name)
                    movidos_finalizado.append(file.name)
                except Exception:
                    logger.error(f"Fallo I/O al mover '{file.name}' a incompletos por 'Finalizado!'.", exc_info=True)
                continue

        # Criterio 2:
        except pd.errors.ParserError as e:
            try:
                config.RUTA_INCOMPLETOS.mkdir(exist_ok=True)
                file.rename(config.RUTA_INCOMPLETOS / file.name)
                movidos_parser_error.append(file.name)
            except Exception:
                logger.error(f"Fallo I/O al mover '{file.name}' a incompletos tras ParserError.", exc_info=True)

        except Exception as e:
            logger.error(f"Error al leer '{file.name}' en validación de Incompletos.", exc_info=True)

    total_movidos = len(movidos_finalizado) + len(movidos_parser_error)
    if total_movidos > 0:
        logger.warning(f"Validación de Incompletos: {total_movidos} archivos a /incompletos (Sin 'Finalizado!': {len(movidos_finalizado)} | ParserError: {len(movidos_parser_error)})")
        # cambiar a debug para no registrar en el log.
        logger.info(f"Archivos sin 'Finalizado!': {movidos_finalizado} | Archivos con ParserError: {movidos_parser_error}")
    else:
        logger.info("Validación de Incompletos: 0 archivos observados. ✅")

    return movidos_finalizado + movidos_parser_error


def moverCorrelativoReiniciado(ruta_staging):
    '''
    - Verifica que las BOLETAS en el archivo vayan en orden secuencial.
    - Las FACTURAS no reinician su correlativo.
    - Retorna una lista con los nombres de los archivos movidos.
    - RUTA_CORRELATIVO_REINICIADO, ENCODING, SEPARADOR importadas del módulo config.
    '''
    regex_correlativo = r'B\d{3}-(\d{6})'
    archivos_movidos = []

    todos_los_csv = list(ruta_staging.glob("*.csv"))
    for file in todos_los_csv:
        try:
            df = pd.read_csv(file, encoding=config.ENCODING, sep=config.SEPARADOR)
            serie_solo_regex = df.iloc[:, 5].str.extract(regex_correlativo)[0].dropna().astype(int)
            if not serie_solo_regex.is_monotonic_increasing:
                try:
                    config.RUTA_CORRELATIVO_REINICIADO.mkdir(exist_ok=True)
                    file.rename(config.RUTA_CORRELATIVO_REINICIADO / file.name)
                    archivos_movidos.append(file.name)
                except Exception:
                    logger.error(f"Fallo I/O al mover '{file.name}' a /correlativo", exc_info=True)

        except Exception as e:
            logger.error(f"Error inesperado al leer '{file.name}' en validación de Correlativos.", exc_info=True)

    if archivos_movidos:
        logger.warning(f"Validación de Correlativos: {len(archivos_movidos)} archivos movidos.")
        logger.info(f"Archivos con erorr en correlativo: {archivos_movidos}")
    else:
        logger.info("Validación Correlativos: 0 archivos observados. ✅")

    return archivos_movidos


def ejecutar_filtrado():
    moverIncompletos(config.RUTA_STAGING)
    moverCorrelativoReiniciado(config.RUTA_STAGING)


if __name__ == '__main__':
    ejecutar_filtrado()