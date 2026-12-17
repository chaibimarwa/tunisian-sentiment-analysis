"""
Configuration commune des tests.
Les tests utilisent une base SQLite temporaire : ils ne touchent jamais
à la vraie base PostgreSQL, et ils marchent même si Docker est éteint.
"""
import os
import tempfile

_dossier = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{os.path.join(_dossier, 'test.db')}"
