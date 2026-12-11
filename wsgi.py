"""Punto de entrada para Vercel (detecta automaticamente `wsgi.py`)."""
import os

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")  # en Vercel solo /tmp se puede escribir

from run import app  # noqa: E402,F401
