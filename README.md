# Pipeline ETL Automatizado

Este proyecto nace para resolver un cuello de botella operativo en la empresa Vrysur: el procesamiento manual de miles de comprobantes de venta diarios. 

La solución implementada es un Pipeline ETL 100% autónomo.
Este sistema se conecta diariamente al servidor de la empresa, descarga las ventas, filtra información inservible y clasifica los datos según el cliente y el día para después distribuir los archivos limpios a sus carpetas de destino.
Si detecta un recibo con errores, lo aísla en una 'cuarentena' para no detener el flujo. Todo esto ocurre en segundos, mientras va registrando cada movimiento y notificando al equipo por Telegram únicamente si se requiere intervención humana.

Anteriormente, la consolidación de esta información era una tarea lenta, repetitiva y propensa a errores.



## 🚀 Arquitectura

### 1. Autogestión Total
El programa es capaz de preparar su propio entorno de trabajo dinamicamente. Al ejecutarse en una nueva máquina, evalúa y construye la estructura de carpetas necesaria en tiempo real. Además, su diseño permite que se ejecute múltiples veces sin duplicar datos ni afectar el proceso actual (ideal para tareas programadas en Windows Task Scheduler).

### 2. Tolerancia a Fallos y Cuarentena
Este negocio trabaja con cajas registradoras que constantemente envían al servidor comprobantes con informacion irrelavante (ruido), incompletos o vacíos por cortes de luz o problemas de conexión.
Cuando el pipeline detecta una anomalía de este tipo, envía el archivo defectuoso a una carpeta de cuarentena (`observados`) para su revisión posterior, y continúa procesando las miles de ventas correctas sin interrumpir el flujo.

### 3. Auditoría y Alertas en Tiempo Real
Cada acción del sistema queda registrada en un archivo `.log` con un formato tabular estricto para facilitar la auditoría. Si ocurre un fallo crítico que impida continuar, el sistema detiene la operación de forma segura y envía inmediatamente una notificación al usuario mediante Telegram.

### 4. Ciberseguridad
Las credenciales del servidor FTP y los tokens de Telegram están absolutamente aislados del código fuente mediante variables de entorno (`.env`).
Para poder probar este sistema, el repositorio incluye plantillas de configuración seguras (`.example`) y un modo demo integrado.



## 🔄 Flujo de Procesamiento

```mermaid
graph TD
    A[Servidor] -->|extraccion| B[Staging/]
    B --> C{filtrado}
    C -->|Requiere revisión|D[Observados/]
    C -->|Archivos aptos| E[Staging/]
    E -->|unificacion| F[Unificados/]
    F -->|separacion_por_fechas| G[Procesados/]
    G -->|carga| H[(Bandejas Locales)]
```



## 📂 Estructura del Proyecto

```text
ETL_VRYSUR/
│ 
├── data/                           # Carpetas creadas dinámicamente por el código.
│   ├── staging
│   ├── observados
│       ├── correlativo
│       ├── incompletos
│   ├── unificados
│   ├── procesados
├── logs/
│ 
├── data_demo/                      # Comprobantes de prueba para simulaciones.
│ 
├── src/
│   ├── config.py                   # Única fuente de verdad de rutas y variables.
│   ├── notificacion_telegram.py    # Módulo para alertas automatizadas.
│   ├── limpieza_carpetas_local.py  # Limpieza de carpetas en data/.
│   ├── extraccion.py               # Conexión a servidor mediante FTPS.
│   ├── filtrado.py                 # Escrutinio de archivos observados.
│   ├── manejo_observados.py        # Gestión de archivos observados.
│   ├── unificacion.py              # Unificación de archivos únicos por cliente.
│   ├── separacion_por_fechas.py    # Consolidación de archivos por cliente y por día.
│   └── carga.py                    # Distribución final de los archivos.
│
├── .env.example                    # Contenedor de las credenciales (variables de entorno).
├── clientes.example.json           # Información de clientes para simulaciones.
├── main.py                         # El orquestador principal.
└── requirements.txt                # Lista de dependencias necesarias.
```



## 🛠️ Cómo Probar este Proyecto (Modo Demo)

1. Clona el repositorio en tu computadora local e ingresa a la carpeta del proyecto.

```
git clone <tu-url-de-github>
cd ETL_VRYSUR
```
2. Crea un entorno virtual (.venv), actívalo según tu sistema operativo e instala las dependencias.
```
python -m venv .venv
pip install -r requirements.txt
```
3. Duplica las plantillas proporcionadas y renombra las copias:
```
Renombra .env.example a .env
Renombra clientes.example.json a clientes.json
```
4. Ejecuta el orquestador principal.
```
py main.py
```



## 🖋️ Autor
Desarrollado por _Diego Medina_ como una solución real para automatizar el procesamiento de comprobantes electrónicos y reducir tareas operativas manuales en VRYSUR.

📧 Linkedin: www.linkedin.com/in/diego-medina-rumaldo
