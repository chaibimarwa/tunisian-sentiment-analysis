"""
Base de données : historique des analyses et corrections des utilisateurs.

L'adresse de la base vient de la variable d'environnement DATABASE_URL :
- par défaut : PostgreSQL lancé avec Docker sur ton PC ;
- dans les tests : une base SQLite temporaire.
Le code est le même dans les deux cas, grâce à SQLAlchemy.
"""
import os
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, String, Text, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://sentiment:sentiment@localhost:5432/sentiment",
)
# Les hébergeurs (Neon, Render…) donnent une adresse « postgresql://… ».
# On précise à SQLAlchemy d'utiliser le pilote psycopg 3 qu'on a installé.
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = "postgresql://" + DATABASE_URL[len("postgres://"):]
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = "postgresql+psycopg://" + DATABASE_URL[len("postgresql://"):]

# pool_pre_ping : vérifie qu'une connexion est encore vivante avant de
# l'utiliser (une base en ligne gratuite coupe les connexions inactives).
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)


def maintenant():
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Analyse(Base):
    """Une prédiction faite par l'API (table 'analyses')."""
    __tablename__ = "analyses"

    id: Mapped[int] = mapped_column(primary_key=True)
    texte: Mapped[str] = mapped_column(Text)
    sentiment: Mapped[str] = mapped_column(String(10))
    confiance: Mapped[float]
    ecriture: Mapped[str] = mapped_column(String(10))
    modele: Mapped[str] = mapped_column(String(100))
    source: Mapped[str] = mapped_column(String(10))  # "texte" ou "fichier"
    cree_le: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=maintenant)

    corrections: Mapped[list["Correction"]] = relationship(back_populates="analyse")
    aspects: Mapped[list["AspectAnalyse"]] = relationship(back_populates="analyse")


class Correction(Base):
    """Un utilisateur signale que le modèle s'est trompé (table 'corrections')."""
    __tablename__ = "corrections"

    id: Mapped[int] = mapped_column(primary_key=True)
    analyse_id: Mapped[int] = mapped_column(ForeignKey("analyses.id"))
    sentiment_correct: Mapped[str] = mapped_column(String(10))
    cree_le: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=maintenant)

    analyse: Mapped[Analyse] = relationship(back_populates="corrections")


class AspectAnalyse(Base):
    """Un thème trouvé dans une analyse, avec son sentiment (table 'aspects')."""
    __tablename__ = "aspects"

    id: Mapped[int] = mapped_column(primary_key=True)
    analyse_id: Mapped[int] = mapped_column(ForeignKey("analyses.id"))
    theme: Mapped[str] = mapped_column(String(20))      # "prix", "livraison"...
    sentiment: Mapped[str] = mapped_column(String(10))  # "positif" ou "negatif"

    analyse: Mapped[Analyse] = relationship(back_populates="aspects")


def creer_tables():
    """Crée les tables si elles n'existent pas encore."""
    Base.metadata.create_all(engine)


def get_session():
    """Fournit une session à chaque requête, puis la ferme (dépendance FastAPI)."""
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
