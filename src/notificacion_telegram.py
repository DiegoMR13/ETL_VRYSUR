import logging
import requests
from src import config


logger = logging.getLogger('etl_vrysur.notificacion_telegram')


def notificar_telegram(msj: str):
    """
    Envía un mensaje de texto a través del bot de Telegram.
    """
    url = f"https://api.telegram.org/bot{config.TELEGRAM_TOKEN}/sendMessage"
    
    payload = {
        "chat_id": config.TELEGRAM_CHAT_ID,
        "text": msj,
        "parse_mode": "HTML"
    }
    
    try:
        respuesta = requests.post(url, data=payload, timeout=10)
        
        if respuesta.status_code == 200:
            logger.info("Notificación enviada a Telegram exitosamente.")
        else:
            logger.error(f"Fallo API Telegram. HTTP {respuesta.status_code}. Detalle: {respuesta.text}")
            
    except requests.exceptions.Timeout:
        logger.error("Timeout (10s) alcanzado al intentar contactar a Telegram.")
        
    except requests.exceptions.RequestException as e:
        logger.error(f"Fallo de red al intentar contactar a Telegram: {e}")
        
    except Exception as e:
        logger.error(f"Error interno inesperado en módulo de notificación: {e}", exc_info=True)