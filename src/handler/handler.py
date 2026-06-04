from typing import Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel

from domain.domain import FigurinhaNotFoundError
from service.service import FigurinhaService


class FigurinhaRequest(BaseModel):
    numero: Optional[str] = None
    tipo: Optional[str] = None
    posicao: Optional[str] = None


def create_router(service: FigurinhaService):
    router = APIRouter()

    @router.post("/figurinha", status_code=201)
    def criar_figurinha(body: FigurinhaRequest):
        try:
            return service.create(body.numero or "", body.tipo or "", body.posicao or "")
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

    @router.get("/figurinha")
    def listar_figurinhas(posicao: Optional[str] = None, tipo: Optional[str] = None):
        try:
            return service.list(posicao=posicao, tipo=tipo)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

    @router.get("/figurinha/{id}")
    def get_figurinha(id: int):
        try:
            return service.get_by_id(id)
        except FigurinhaNotFoundError:
            raise HTTPException(status_code=404, detail="figurinha não encontrada")

    @router.put("/figurinha/{id}")
    def atualizar_figurinha(id: int, body: FigurinhaRequest):
        try:
            return service.update(id, body.numero or "", body.tipo or "", body.posicao or "")
        except FigurinhaNotFoundError:
            raise HTTPException(status_code=404, detail="figurinha não encontrada")
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

    @router.delete("/figurinha/{id}")
    def deletar_figurinha(id: int):
        try:
            service.delete(id)
            return Response(status_code=204)
        except FigurinhaNotFoundError:
            raise HTTPException(status_code=404, detail="figurinha não encontrada")

    @router.get("/booster")
    def abrir_booster():
        return service.booster()

    return router
