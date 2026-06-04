from datetime import datetime
from enum import Enum

from pydantic import BaseModel


class TipoFigurinha(str, Enum):
    comum = "comum"
    brilhante = "brilhante"
    legends_ouro = "legends_ouro"
    legends_prata = "legends_prata"
    legends_bronze = "legends_bronze"


class PosicaoFigurinha(str, Enum):
    goleiro = "Goleiro"
    zagueiro = "Zagueiro"
    meio_campista = "Meio-campista"
    atacante = "Atacante"


class Figurinha(BaseModel):
    id: int
    numero: str
    tipo: TipoFigurinha
    posicao: PosicaoFigurinha
    created_at: datetime
    updated_at: datetime


class FigurinhaNotFoundError(Exception):
    pass
