import sys
import logging
import socket
import ssl
from ftplib import FTP_TLS, FTP, error_perm
from pathlib import Path
from src import config
from src import notificacion_telegram


logger = logging.getLogger('etl_vrysur.extraccion')


def verificar_credenciales():
    if not all([config.FTP_HOST, config.FTP_USER, config.FTP_PASS]):
        logger.critical("Credenciales FTP faltantes. Verificar el archivo .env.")
        raise ValueError("Credenciales FTP incompletas.")


def descargar_comprobantes_ftp(ruta_staging: Path) -> None:
    """
    Se conecta al buzón FTP de Vrysur.
    Implementa un 'Fallback' de seguridad: intenta primero FTPS (cifrado). 
    Si el certificado SSL del cPanel expiró o el puerto está bloqueado, 
    degrada la conexión a FTP estándar para evitar que el pipeline se caiga.
    """
    # --- Conexión FTP(S) ---
    ftp = None
    
    try:
        logger.info(f"Intentando conexión FTPS (cifrada) a {config.FTP_HOST}...")
        ftp = FTP_TLS(config.FTP_HOST, timeout=30)
        ftp.login(config.FTP_USER, config.FTP_PASS)
        ftp.prot_p() 
        logger.info("Conexión FTPS exitosa.")
        
    except (error_perm, socket.timeout, ConnectionRefusedError, ssl.SSLError) as e:
        logger.warning(f"FTPS falló (SSL caducado o bloqueado). Motivo: {e} | Iniciando Fallback FTP...")
        
        try:
            ftp = FTP(config.FTP_HOST, timeout=30)
            ftp.login(config.FTP_USER, config.FTP_PASS)
            logger.warning("Conexión FTP estándar (texto plano) establecida por contingencia.")
        except Exception:
            logger.critical("Fallo total de red: El servidor rechazó tanto FTPS como FTP.", exc_info=True)
            raise

    # --- Extracción / Descarga ---
    try:
        archivos_en_servidor = [f for f in ftp.nlst() if f.lower().endswith('.csv')]
        logger.info(f"Se detectaron {len(archivos_en_servidor)} archivos CSV en el servidor.")

        if not archivos_en_servidor:
            msj_vacio = "No hay archivos CSV nuevos en el servidor. Deteniendo ETL."
            logger.info(msj_vacio)
            notificacion_telegram.notificar_telegram(msj_vacio)
            sys.exit(0)

        archivos_exitosos = 0
        for archivo in archivos_en_servidor:
            ruta_local = ruta_staging / archivo
            # para no listar los comprobantes en el log, cambiar la severidad a DEBUG
            logger.info(f"Descargando comprobante -> {archivo}")

            try:
                with open(ruta_local, 'wb') as local_file:
                    ftp.retrbinary(f"RETR {archivo}", local_file.write)
                archivos_exitosos += 1
            except Exception as e_archivo:
                logger.error(f"Fallo I/O al descargar '{archivo}'. Motivo: {e_archivo}")
                continue 

        logger.info(f"Descarga completada. {archivos_exitosos}/{len(archivos_en_servidor)} comprobantes transferidos a staging.")

    except Exception:
        logger.critical("Error fatal durante el ciclo de extracción FTP.", exc_info=True)
        raise

    finally:
        if ftp: 
            try:
                ftp.quit()
                logger.debug("Sesión FTP(S) cerrada limpiamente.")
            except Exception:
                ftp.close()
                logger.debug("Sesión FTP(S) forzada a cerrar tras error en el comando QUIT.")


if __name__ == '__main__':
    logger.info('EJECUCION EN SOLITARIO INICIADA.')
    verificar_credenciales()
    descargar_comprobantes_ftp(config.RUTA_STAGING)