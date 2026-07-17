"""Manejo de observados después de aplicar filtrado.py"""

import logging
from src import config
from src import notificacion_telegram



logger = logging.getLogger('etl_vrysur.manejo_observados')



def manejo_correlativo_reiniciado ():
    """ 
    Si un archivo tiene el correlativo reiniciado:
        Todos los demás archivos que empiecen con el mismo nombre 
        deben pasar a la carpeta de observados/correlativo_reiniciado
    """
    try:
        archivos_reiniciados = [f for f in config.RUTA_CORRELATIVO_REINICIADO.iterdir() if f.is_file()]

        if not archivos_reiniciados:
            return 
        
        set_correlativos_reiniciados = set()
        for f in archivos_reiniciados:
            logger.warning(f'- {f.name}')
            set_correlativos_reiniciados.add(f.name[:6])

        coincidencias = (f for f in config.RUTA_STAGING.iterdir() 
                        if f.is_file() and f.name[:6] in set_correlativos_reiniciados)

        for f in coincidencias:
            nueva_ruta = config.RUTA_CORRELATIVO_REINICIADO / f.name
            f.rename(nueva_ruta)
        
        nombres_archivos_reiniciados = '\n'.join(f.name for f in archivos_reiniciados)
        msj = f'🚨 ARCHIVOS CON CORRELATIVO REINICIADO ENCONTRADOS:{nombres_archivos_reiniciados}'
        notificacion_telegram.notificar_telegram(msj)

    except:
        logger.error('Error en el manejo de archivos con Correlativo Reiniciado.', exc_info=True)


def manejo_incompletos():
    """ 
    Los archivos incompletos deben ser ignorados
    pero se debe registrar en el logger y notificar por telegram
    """
    try:
        archivos_incompletos = [f for f in config.RUTA_INCOMPLETOS.iterdir() if f.is_file()]

        if not archivos_incompletos:
            return

        logger.warning('🚨 ARCHIVOS INCOMPLETOS ENCONTRADOS')

        nombres_archivos_incompletos = []
        for f in archivos_incompletos:
            logger.warning(f'- {f.name}')
            nombres_archivos_incompletos.append(f.name)

        lista_archivos_str = '\n'.join(nombres_archivos_incompletos)
        msj = f'🚨 ARCHIVOS INCOMPLETOS ENCONTRADOS:{lista_archivos_str}'

        notificacion_telegram.notificar_telegram(msj)
    
    except:
        logger.error('Error en el manejo de archivos Incompletos.', exc_info=True)



def manejo_observados():
    """Ejecuta las funciones de manejo para correlativos reiniciados y archivos incompletos."""
    manejo_correlativo_reiniciado()
    manejo_incompletos()
