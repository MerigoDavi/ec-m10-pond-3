import pytest
from collections import Counter
from datetime import datetime, timezone
from unittest.mock import MagicMock

from domain.domain import Figurinha, FigurinhaNotFoundError, PosicaoFigurinha, TipoFigurinha
from service.service import FigurinhaService


def _figurinha(**kwargs):
    base = dict(
        id=1,
        numero="BRA 15",
        tipo=TipoFigurinha.comum,
        posicao=PosicaoFigurinha.atacante,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    return Figurinha(**{**base, **kwargs})


@pytest.fixture
def repo():
    return MagicMock()


@pytest.fixture
def service(repo):
    return FigurinhaService(repo)


# --- create ---

def test_create_valido(service, repo):
    repo.create.return_value = _figurinha()
    result = service.create("BRA 15", "comum", "Atacante")
    repo.create.assert_called_once_with("BRA 15", TipoFigurinha.comum, PosicaoFigurinha.atacante)
    assert result.numero == "BRA 15"


def test_create_numero_vazio(service):
    with pytest.raises(ValueError, match="numero"):
        service.create("", "comum", "Atacante")


def test_create_tipo_invalido(service):
    with pytest.raises(ValueError, match="tipo"):
        service.create("BRA 15", "raro", "Atacante")


def test_create_posicao_invalida(service):
    with pytest.raises(ValueError, match="posição"):
        service.create("BRA 15", "comum", "Lateral")


def test_create_todos_campos_vazios(service):
    with pytest.raises(ValueError):
        service.create("", "", "")


# --- list ---

def test_list_sem_filtro(service, repo):
    repo.find_all.return_value = [_figurinha()]
    result = service.list()
    repo.find_all.assert_called_once_with(posicao=None, tipo=None)
    assert len(result) == 1


def test_list_com_filtro_posicao(service, repo):
    repo.find_all.return_value = [_figurinha()]
    service.list(posicao="Atacante")
    repo.find_all.assert_called_once_with(posicao=PosicaoFigurinha.atacante, tipo=None)


def test_list_com_filtro_tipo(service, repo):
    repo.find_all.return_value = []
    service.list(tipo="brilhante")
    repo.find_all.assert_called_once_with(posicao=None, tipo=TipoFigurinha.brilhante)


def test_list_posicao_invalida(service):
    with pytest.raises(ValueError, match="posição"):
        service.list(posicao="Lateral")


def test_list_tipo_invalido(service):
    with pytest.raises(ValueError, match="tipo"):
        service.list(tipo="raro")


# --- get_by_id ---

def test_get_by_id_encontrado(service, repo):
    repo.find_by_id.return_value = _figurinha()
    result = service.get_by_id(1)
    assert result.id == 1


def test_get_by_id_nao_encontrado(service, repo):
    repo.find_by_id.side_effect = FigurinhaNotFoundError()
    with pytest.raises(FigurinhaNotFoundError):
        service.get_by_id(999)


# --- update ---

def test_update_valido(service, repo):
    repo.update.return_value = _figurinha(tipo=TipoFigurinha.brilhante)
    result = service.update(1, "BRA 15", "brilhante", "Atacante")
    assert result.tipo == TipoFigurinha.brilhante


def test_update_tipo_invalido(service):
    with pytest.raises(ValueError, match="tipo"):
        service.update(1, "BRA 15", "raro", "Atacante")


def test_update_nao_encontrado(service, repo):
    repo.update.side_effect = FigurinhaNotFoundError()
    with pytest.raises(FigurinhaNotFoundError):
        service.update(999, "BRA 15", "comum", "Atacante")


# --- delete ---

def test_delete_chama_repo(service, repo):
    service.delete(1)
    repo.delete.assert_called_once_with(1)


def test_delete_nao_encontrado(service, repo):
    repo.delete.side_effect = FigurinhaNotFoundError()
    with pytest.raises(FigurinhaNotFoundError):
        service.delete(999)


# --- booster ---

def _pool(n_comum=10, n_ouro=3, n_prata=4, n_bronze=5):
    now = datetime.now(timezone.utc)
    cards = []
    idx = 1
    for _ in range(n_comum):
        cards.append(Figurinha(id=idx, numero=f"COM {idx:02d}", tipo=TipoFigurinha.comum,
                               posicao=PosicaoFigurinha.atacante, created_at=now, updated_at=now))
        idx += 1
    for _ in range(n_ouro):
        cards.append(Figurinha(id=idx, numero=f"ORO {idx:02d}", tipo=TipoFigurinha.legends_ouro,
                               posicao=PosicaoFigurinha.atacante, created_at=now, updated_at=now))
        idx += 1
    for _ in range(n_prata):
        cards.append(Figurinha(id=idx, numero=f"PRT {idx:02d}", tipo=TipoFigurinha.legends_prata,
                               posicao=PosicaoFigurinha.atacante, created_at=now, updated_at=now))
        idx += 1
    for _ in range(n_bronze):
        cards.append(Figurinha(id=idx, numero=f"BRZ {idx:02d}", tipo=TipoFigurinha.legends_bronze,
                               posicao=PosicaoFigurinha.atacante, created_at=now, updated_at=now))
        idx += 1
    return cards


def test_booster_vazio_sem_figurinhas(service, repo):
    repo.find_all.return_value = []
    assert service.booster() == []


def test_booster_max_15_cartas(service, repo):
    repo.find_all.return_value = _pool()
    result = service.booster()
    assert len(result) <= 15


def test_booster_max_2_da_mesma_carta(service, repo):
    repo.find_all.return_value = _pool()
    for _ in range(10):
        result = service.booster()
        count = Counter(c.id for c in result)
        assert max(count.values()) <= 2


def test_booster_max_1_legends_ouro(service, repo):
    repo.find_all.return_value = _pool(n_ouro=5)
    for _ in range(10):
        result = service.booster()
        ouro = [c for c in result if c.tipo == TipoFigurinha.legends_ouro]
        assert len(ouro) <= 1


def test_booster_max_2_legends_prata(service, repo):
    repo.find_all.return_value = _pool(n_prata=6)
    for _ in range(10):
        result = service.booster()
        prata = [c for c in result if c.tipo == TipoFigurinha.legends_prata]
        assert len(prata) <= 2


def test_booster_max_3_legends_bronze(service, repo):
    repo.find_all.return_value = _pool(n_bronze=8)
    for _ in range(10):
        result = service.booster()
        bronze = [c for c in result if c.tipo == TipoFigurinha.legends_bronze]
        assert len(bronze) <= 3


def test_booster_retorna_lista_de_figurinhas(service, repo):
    repo.find_all.return_value = _pool()
    result = service.booster()
    assert all(isinstance(c, Figurinha) for c in result)
