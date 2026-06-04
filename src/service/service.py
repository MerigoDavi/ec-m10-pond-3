from __future__ import annotations

import random
from collections import Counter
from typing import Optional

from domain.domain import Figurinha, PosicaoFigurinha, TipoFigurinha
from repository.repository import FigurinhaRepository


class FigurinhaService:
    def __init__(self, repo: FigurinhaRepository):
        self.repo = repo

    def _valida_campos(self, numero: str, tipo: str, posicao: str):
        if not numero.strip():
            raise ValueError("campo 'numero' é obrigatório")
        if not tipo.strip():
            raise ValueError("campo 'tipo' é obrigatório")
        if not posicao.strip():
            raise ValueError("campo 'posicao' é obrigatório")
        try:
            tipo_enum = TipoFigurinha(tipo)
        except ValueError:
            raise ValueError(f"tipo inválido: '{tipo}'. Valores aceitos: {[t.value for t in TipoFigurinha]}")
        try:
            posicao_enum = PosicaoFigurinha(posicao)
        except ValueError:
            raise ValueError(f"posição inválida: '{posicao}'. Valores aceitos: {[p.value for p in PosicaoFigurinha]}")
        return tipo_enum, posicao_enum

    def create(self, numero: str, tipo: str, posicao: str) -> Figurinha:
        tipo_enum, posicao_enum = self._valida_campos(numero, tipo, posicao)
        return self.repo.create(numero.strip(), tipo_enum, posicao_enum)

    def list(self, posicao: Optional[str] = None, tipo: Optional[str] = None) -> list[Figurinha]:
        posicao_enum = None
        tipo_enum = None
        if posicao:
            try:
                posicao_enum = PosicaoFigurinha(posicao)
            except ValueError:
                raise ValueError(f"posição inválida: '{posicao}'. Valores aceitos: {[p.value for p in PosicaoFigurinha]}")
        if tipo:
            try:
                tipo_enum = TipoFigurinha(tipo)
            except ValueError:
                raise ValueError(f"tipo inválido: '{tipo}'. Valores aceitos: {[t.value for t in TipoFigurinha]}")
        return self.repo.find_all(posicao=posicao_enum, tipo=tipo_enum)

    def get_by_id(self, id: int) -> Figurinha:
        return self.repo.find_by_id(id)

    def update(self, id: int, numero: str, tipo: str, posicao: str) -> Figurinha:
        tipo_enum, posicao_enum = self._valida_campos(numero, tipo, posicao)
        return self.repo.update(id, numero.strip(), tipo_enum, posicao_enum)

    def delete(self, id: int):
        self.repo.delete(id)

    def booster(self) -> list[Figurinha]:
        all_figurinhas = self.repo.find_all()
        if not all_figurinhas:
            return []

        tipo_limits = {
            TipoFigurinha.legends_ouro: 1,
            TipoFigurinha.legends_prata: 2,
            TipoFigurinha.legends_bronze: 3,
        }

        pack = []
        id_count: Counter = Counter()
        tipo_count: Counter = Counter()
        pool = all_figurinhas.copy()
        for _ in range(2):
            random.shuffle(pool)
            for card in pool:
                if len(pack) >= 15:
                    break
                if id_count[card.id] >= 2:
                    continue
                limit = tipo_limits.get(card.tipo)
                if limit is not None and tipo_count[card.tipo] >= limit:
                    continue
                pack.append(card)
                id_count[card.id] += 1
                tipo_count[card.tipo] += 1

        random.shuffle(pack)
        return pack
