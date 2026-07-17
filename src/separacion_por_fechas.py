import sys
import datetime
import re
import logging
from pathlib import Path
from src import config


logger = logging.getLogger('etl_vrysur.separacion_por_fechas')


def extraer_fecha(linea: str) -> str:
    """
    === RETORNA LA FECHA EN FORMATO AAMMDD ===
    - Extrae la fecha de un string de este estilo:
    '1;1;1;101;14;" 3- 2-25 1  7:28                        "'
    - Primero separa el texto en una lista de str mediante .split()
    - Luego obtiene la fecha del 6to elemento mediante regex.
    - elimina los espacios en blanco con un replace().
    - convierte el string a un objeto fecha y retorna el str de la fecha con formato adecuado.
    """
    partes = linea.split(';')
    match = re.search(r'(\d{1,2})-\s*(\d{1,2})-(\d{2})', partes[5])
    dia, mes, anio = match.groups()
    fecha_str = f"{dia}-{mes}-{anio}".replace(" ","")
    fecha = datetime.datetime.strptime(fecha_str, "%d-%m-%y")
    return fecha.strftime("%y%m%d")



def creacion_diccionario_de_fechas(csv: Path,
                                    encoding: str = config.ENCODING,
                                    ):
    """
    - busca linea por linea la palabra 'BOLETA' o 'FACTURA'.
      cualquiera de las 2 inicia la copia de cada linea en una lista de str.
        - variable llamada buffer.
        - se guarda el tipo de comprobante en una variable.
    - Se evalua si hay correciones en el comprobante y las omite.
    - se termine la copia de lineas hasta encontrar una linea que contenga una fecha. (con regex)
    - si no existe la llave en el diccionario:
        se crea la llave
    - se hace un append del buffer.
    - el if buffer: sirve para validar que la lista ya contiene las lineas del comprobante.
    """
    dicc_fechas ={}
    buffer = []
    correcion_encontrada = False
    tipo = 'ERRORR'

    try:
        with open(csv, "r", encoding=encoding) as archivo:
            for linea in archivo:
                if correcion_encontrada:
                    correcion_encontrada = False
                    continue

                if "BOLETA" in linea or "FACTURA" in linea:
                    if 'BOLETA' in linea:
                        tipo = 'BOLETA'
                    else:
                        tipo = 'FACTUR'
                    buffer = [linea]
                    continue

                elif 'CORRECCION' in linea:
                    if buffer:
                        buffer.pop()
                        correcion_encontrada = True
                    continue

                elif re.search(r'\d{1,2}-\s*\d{1,2}-\d{2}', linea):
                    if buffer:
                        buffer.append(linea)
                        fecha = extraer_fecha(linea)
                        nombre_comprobante = f'{csv.name[:6]}_{fecha}_{tipo}'

                        if nombre_comprobante not in dicc_fechas:
                            dicc_fechas[nombre_comprobante] = []
                        dicc_fechas[nombre_comprobante].append(buffer)
                        buffer = [] # Cambia la refencia de buffer a una lista nueva y vacia para que no se modifique la lista agregada al diccionario

                else:
                    if buffer:
                        buffer.append(linea)
    except Exception:
        logger.error(f"Error de lectura en el archivo unificado '{csv.name}.", exc_info=True)

    return dicc_fechas



def creacion_archivos_por_fechas (dicc_fechas: dict,
                                  ruta_destino: Path = config.RUTA_PROCESADOS,
                                  encoding: str = config.ENCODING):
    """
    Crea archivos separados por fecha a partir del diccionario de fechas.
    """
    separador = '1;1;1;101;1;"         001 001                        "'
    archivos_generados = 0

    for nombre_comprobante, lista_comprobantes in dicc_fechas.items():
        with open(ruta_destino/f'{nombre_comprobante}.csv', "w", encoding=encoding) as archivo:
            for comprobante in lista_comprobantes:
                archivo.writelines(comprobante)
                archivo.write(f'{separador}\n')
        archivos_generados +=1
    
    return archivos_generados



def ejecutar_separacion(ruta_unificados: Path = config.RUTA_UNIFICADOS):
    logger.info("Iniciando separación de archivos por fechas...")
    
    todos_los_csv = list(ruta_unificados.glob("*.csv"))
        
    total_generados = 0
    
    for csv in todos_los_csv:
        dicc_fechas = creacion_diccionario_de_fechas(csv, config.ENCODING)
        if dicc_fechas:
            archivos_generados = creacion_archivos_por_fechas(dicc_fechas, config.RUTA_PROCESADOS, config.ENCODING)
            total_generados += archivos_generados
            
    logger.info(f"Separación por fechas finalizada. {total_generados} nuevos CSV generados en /procesados.")



if __name__ == '__main__':
    ejecutar_separacion(config.RUTA_UNIFICADOS)