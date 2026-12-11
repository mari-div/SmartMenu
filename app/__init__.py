"""SmartMenu: fabrica de la aplicacion Flask."""
import os

from flask import Flask, jsonify, render_template, request
from werkzeug.middleware.proxy_fix import ProxyFix

from .config import CLAVE_SECRETA_DEV, Config, clave_derivada
from .extensions import db


def create_app(config_class=Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)
    if app.config["EN_LA_NUBE"]:
        if app.config["SECRET_KEY"] == CLAVE_SECRETA_DEV:
            app.config["SECRET_KEY"] = clave_derivada(os.getenv("DATABASE_URL", ""))
        # Render y Vercel van delante como proxy: se leen la IP real y el HTTPS (para los QR)
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
    db.init_app(app)

    from . import models  # noqa: F401  (registra las tablas)
    from .auth import csrf_token, usuario_actual, verificar_csrf
    from .cli import registrar_comandos
    from .models import ETIQUETA_ROL
    from .rutas import admin, api, auth, cliente, cocina, mozo

    for modulo in (cliente, auth, mozo, cocina, api, admin):
        app.register_blueprint(modulo.bp)
    registrar_comandos(app)
    app.jinja_env.globals["csrf_token"] = csrf_token
    app.before_request(verificar_csrf)

    @app.context_processor
    def datos_comunes():
        """Disponible en todas las plantillas: usuario actual y moneda."""
        usuario = usuario_actual()
        return {"usuario": usuario, "etiqueta_rol": ETIQUETA_ROL.get(usuario.rol) if usuario else "",
                "MONEDA": "S/"}

    @app.errorhandler(404)
    def no_encontrado(e):
        if request.path.startswith("/api/"):
            return jsonify(error="No encontrado"), 404
        return render_template("404.html"), 404

    @app.after_request
    def cabeceras_seguridad(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        resp.headers.setdefault("Referrer-Policy", "same-origin")
        return resp

    return app
