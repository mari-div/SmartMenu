"""Configuracion de la aplicacion (lee variables del archivo .env)."""
import hashlib
import os
import time

from dotenv import load_dotenv

load_dotenv()

# Render y Vercel definen estas variables; en la computadora no existen
EN_LA_NUBE = bool(os.getenv("RENDER") or os.getenv("VERCEL"))
CLAVE_SECRETA_DEV = "dev-cambiar-en-produccion"


def url_base_datos(url: str) -> str:
    """Neon y Render entregan 'postgres://' o 'postgresql://'; SQLAlchemy necesita el driver."""
    for prefijo in ("postgres://", "postgresql://"):
        if url.startswith(prefijo):
            return "postgresql+psycopg2://" + url[len(prefijo):]
    return url


def clave_derivada(url_secreta: str) -> str:
    """Si no hay SECRET_KEY en la nube, se deriva de la URL de la base (que ya es secreta)."""
    if not url_secreta:
        raise RuntimeError("Falta la variable de entorno DATABASE_URL")
    return hashlib.sha256(f"smartmenu:{url_secreta}".encode()).hexdigest()


# Los servidores usan UTC: sin esto el Happy hour y los reportes del dia salen corridos.
# "<-05>5" es la hora de Peru (UTC-5, sin horario de verano).
if EN_LA_NUBE and hasattr(time, "tzset"):
    os.environ["TZ"] = os.getenv("ZONA_HORARIA", "<-05>5")
    time.tzset()


class Config:
    SQLALCHEMY_DATABASE_URI = url_base_datos(os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg2://postgres:postgres@localhost:5432/smartmenu",
    ))
    # Las bases en la nube cierran conexiones inactivas: se comprueban antes de usarlas
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True, "pool_recycle": 280}
    SECRET_KEY = os.getenv("SECRET_KEY") or CLAVE_SECRETA_DEV
    # Cuantos platos puede preparar la cocina "en paralelo" (usado en las estimaciones)
    ESTACIONES_COCINA = int(os.getenv("ESTACIONES_COCINA", "3"))
    # Direccion publica para los QR (ej. http://192.168.1.20:5000 para que el celular del cliente llegue)
    BASE_URL = os.getenv("BASE_URL", "")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"          # el navegador no envia la sesion en POST de otros sitios
    SESSION_COOKIE_SECURE = EN_LA_NUBE       # en la nube la sesion solo viaja por HTTPS
    EN_LA_NUBE = EN_LA_NUBE


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SECRET_KEY = "pruebas"
