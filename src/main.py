from fastapi import FastAPI

from handler.handler import create_router
from repository.repository import FigurinhaRepository
from service.service import FigurinhaService

repo = FigurinhaRepository("figurinhas.db")
service = FigurinhaService(repo)

app = FastAPI()
app.include_router(create_router(service))
