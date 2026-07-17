import pandas as pd
import logging
from pathlib import Path
from collections import defaultdict
from src import config


logger = logging.getLogger('etl_vrysur.unificacion')


def crear_dict_rutas_por_cliente(ruta_staging: Path = config.RUTA_STAGING) -> dict[str, list[Path]]:
    """
    ==== Utiliza defaultdict() para evitar usar if ====
    1. Escanea la ruta staging.
    2. itera sobre cada archivo.
    3. extrae el cliente_id (6 primeros caracteres) y crea llaves en un dic por cada uno.
    4. agrupa las rutas de los archivos en listas por cada llave de cliente.
    5. retorna el diccionario con la estructura:
        {'cliente_id1': [ruta1, ruta2, ...],
         'cliente_id2': [ruta3, ruta4, ...],
         ...}
    """
    todos_los_csv = ruta_staging.glob('*.csv')

    # Crea un diccionario donde si pido una llave que no existe,
    # automáticamente pone una lista vacía (list) por defecto".
    dic_rutas_por_cliente = defaultdict(list)

    for file in todos_los_csv:
        cliente_id = file.name[:6]
        dic_rutas_por_cliente[cliente_id].append(file)

    return dic_rutas_por_cliente



def consolidar_y_exportar(archivos_por_cliente: dict[str, list[Path]],
                          ruta_destino: Path = config.RUTA_UNIFICADOS,
                          encoding: str = config.ENCODING,
                          separador: str = config.SEPARADOR) -> None:
    """
    1. toma el diccionario exportado por la funcion anterior.
    2. itera sobre cada cliente.
        - ordena las rutas de la lista con sort(),
        - concatena los archivos en un nuevo DataFrame.
        - exporta el resultado en un CSV unificado.
        - mueve a la carpeta 'unificados' (ruta_destino).
    """
    for cliente_id, lista_archivos in archivos_por_cliente.items():
        lista_archivos.sort()
        dataframes = []

        for archivo in lista_archivos:
            try:
                df = pd.read_csv(archivo, encoding=encoding, sep=separador)
                dataframes.append(df)
            except pd.errors.EmptyDataError:
                logger.warning(f"Omitido archivo sin datos durante unificación: {archivo.name}")
            except Exception:
                logger.error(f"Fallo al leer '{archivo.name}' para el cliente {cliente_id}.", exc_info=True)

        if dataframes:
            try:
                df_consolidado = pd.concat(dataframes, ignore_index=True)
                nombre_archivo_salida = f"{cliente_id}_UNIFICADO.csv"
                ruta_salida = ruta_destino / nombre_archivo_salida

                df_consolidado.to_csv(ruta_salida, sep=separador, encoding=encoding, index=False)
                
            except Exception:
                logger.error(f"Error al concatenar/exportar el consolidado del cliente {cliente_id}.", exc_info=True)



def ejecutar_unificacion(ruta_staging: Path = config.RUTA_STAGING,
                         ruta_destino: Path = config.RUTA_UNIFICADOS,
                         encoding: str = config.ENCODING,
                         separador: str = config.SEPARADOR) -> None:
    """
    Función orquestadora del módulo de unificación.
    """
    archivos_agrupados = crear_dict_rutas_por_cliente(ruta_staging)
    consolidar_y_exportar(archivos_agrupados, ruta_destino, encoding, separador)


if __name__ == '__main__':
    ejecutar_unificacion()
