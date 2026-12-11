"""Comandos de terminal:  flask --app run <comando>"""
import os

import click

from app.extensions import db


def registrar_comandos(app):
    @app.cli.command("init-db")
    def init_db():
        """Crea las tablas en la base de datos."""
        db.create_all()
        click.echo("Tablas creadas.")

    @app.cli.command("reset-db")
    @click.confirmation_option(prompt="Esto BORRA todos los datos. ¿Continuar?")
    def reset_db():
        """Borra y vuelve a crear todas las tablas."""
        db.drop_all()
        db.create_all()
        click.echo("Base de datos reiniciada.")

    @app.cli.command("sembrar")
    @click.option("--mesas", default=10, show_default=True, help="Cantidad de mesas")
    def sembrar(mesas):
        """Carga el menu de ejemplo, las mesas y los usuarios de prueba."""
        from app.seed import sembrar_menu, sembrar_mesas, sembrar_usuarios
        db.create_all()
        click.echo("Menú creado." if sembrar_menu() else "El menú ya existía.")
        click.echo(f"Mesas nuevas: {sembrar_mesas(mesas)}")
        click.echo(f"Usuarios nuevos: {sembrar_usuarios()}  (admin/admin123, mozo1/mozo123, cocina1/cocina123)")

    @app.cli.command("generar-datos")
    @click.option("--dias", default=45, show_default=True)
    @click.option("--semilla", default=42, show_default=True)
    def generar_datos(dias, semilla):
        """Simula un historial de pedidos para el analisis."""
        from analisis.generador import generar_historial
        n = generar_historial(dias=dias, semilla=semilla)
        click.echo(f"Pedidos simulados: {n}")

    @app.cli.command("preparar-demo")
    @click.option("--dias", default=45, show_default=True, help="Dias de historial simulado")
    @click.confirmation_option(prompt="Esto BORRA todos los datos y deja una demostración lista. ¿Continuar?")
    def preparar_demo(dias):
        """Todo en uno para la exposicion: reinicia la base, siembra y simula el historial."""
        from analisis.generador import generar_historial
        from app.seed import sembrar_menu, sembrar_mesas, sembrar_usuarios
        db.drop_all()
        db.create_all()
        sembrar_menu()
        sembrar_mesas(10)
        sembrar_usuarios()
        n = generar_historial(dias=dias)
        click.echo(f"Listo: menú, 10 mesas, usuarios y {n} pedidos simulados.")
        click.echo("Usuarios: admin/admin123 · mozo1/mozo123 · cocina1/cocina123")

    @app.cli.command("preparar-nube")
    def preparar_nube():
        """Deja lista la base de datos en internet. No borra nada y se puede repetir."""
        from analisis.generador import generar_historial
        from app.models import Pedido, Usuario
        from app.seed import USUARIOS, sembrar_menu, sembrar_mesas, sembrar_usuarios
        db.create_all()
        sembrar_menu()
        sembrar_mesas(10)
        existentes = {u.username for u in Usuario.query.all()}
        if any(u[0] not in existentes for u in USUARIOS):
            # Las claves de desarrollo estan publicadas en GitHub: en internet no se usan
            claves = {rol: os.getenv(f"CLAVE_{rol.upper()}", "") for rol in ("admin", "mozo", "cocina")}
            if any(len(c) < 8 for c in claves.values()):
                raise click.ClickException(
                    "Define CLAVE_ADMIN, CLAVE_MOZO y CLAVE_COCINA (mínimo 8 caracteres).")
            click.echo(f"Usuarios nuevos: {sembrar_usuarios(claves)}")
        if Pedido.query.first() is None:
            click.echo(f"Pedidos de demostración: {generar_historial(dias=45)}")
        click.echo("Base de datos lista.")

    @app.cli.command("reporte")
    def reporte():
        """Imprime el analisis y guarda los graficos en docs/graficos."""
        from analisis.reporte import generar_reporte
        generar_reporte(db.engine)
