"""Ajustes para publicar en internet (Render y Vercel)."""
import pytest

from app.config import clave_derivada, url_base_datos
from app.extensions import db
from app.models import Usuario
from app.seed import sembrar_usuarios


@pytest.mark.parametrize("url", ["postgres://u:c@host/bd", "postgresql://u:c@host/bd"])
def test_la_url_de_neon_o_render_usa_el_driver(url):
    assert url_base_datos(url) == "postgresql+psycopg2://u:c@host/bd"


def test_otras_urls_no_se_tocan():
    assert url_base_datos("sqlite:///x.db") == "sqlite:///x.db"


def test_las_claves_de_la_nube_reemplazan_a_las_de_desarrollo(app):
    Usuario.query.delete()
    db.session.commit()
    sembrar_usuarios({"admin": "clave-segura-1"})
    admin = Usuario.query.filter_by(username="admin").one()
    assert admin.check_password("clave-segura-1")
    assert not admin.check_password("admin123")


def test_el_login_publicado_no_muestra_las_claves_de_demo(app, client):
    assert "admin123" in client.get("/login").get_data(as_text=True)
    app.config["EN_LA_NUBE"] = True
    assert "admin123" not in client.get("/login").get_data(as_text=True)


def test_preparar_nube_exige_claves_antes_de_crear_usuarios(app, monkeypatch):
    for variable in ("CLAVE_ADMIN", "CLAVE_MOZO", "CLAVE_COCINA"):
        monkeypatch.delenv(variable, raising=False)
    Usuario.query.delete()
    db.session.commit()
    resultado = app.test_cli_runner().invoke(args=["preparar-nube"])
    assert resultado.exit_code != 0
    assert Usuario.query.count() == 0


def test_la_clave_derivada_es_estable_y_exige_base_de_datos():
    assert clave_derivada("postgres://a") == clave_derivada("postgres://a")
    assert clave_derivada("postgres://a") != clave_derivada("postgres://b")
    with pytest.raises(RuntimeError):
        clave_derivada("")
