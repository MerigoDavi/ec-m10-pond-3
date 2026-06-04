# API de Figurinhas - Copa do Mundo

Escolhi Python por ser a linguagem que conheço mais sem a necessidade de verificar a documentação a cada dois segundos quando dá erro de sintaxe. Para o framework fiquei entre Flask e FastAPI. Pessoalmente, escolhi o FastAPI já que já é gerado nativamente em /docs, a documentação das APIs com o Swagger, diferente do Flask que precisaria ainda de mais configurações para isso, e já fiz pequenos projetos pessoais com o FastAPI, então conheço a estrutura básica.

Para começar, criei o ambiente virtual e instalei as dependências (dependências essas que tive que pesquisar quais eram):

```bash
cd src
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Na própria documentação de Get Started do FastAPI, ele passa um techo básico para rodar, que usei para validar se todo o ambiente estava configurado certo.

Para rodar a API, usei sempre o:

```bash
uvicorn main:app --reload
```

O servidor sobe em `http://localhost:8000` e atualmente, clonando o repo, o banco `figurinhas.db` é criado automaticamente na primeira vez que a aplicação sobe.

Para rodar os testes:

```bash
pytest
```

Os testes ficam em `src/tests/` e são separados em dois arquivos. O `test_service.py` testa a camada de service isolada, sem banco nenhum, que usei `unittest.mock.MagicMock` no lugar do repository, que é exatamente o ponto de usar injeção de dependência via construtor (pesquisei e encontrei essa nomenclatura), então na hora do teste, troco o repositório real por um mock e verifico se o service chamou os métodos certos com os argumentos certos. O `test_handler.py` testa os endpoints HTTP de ponta a ponta com o `TestClient` do FastAPI; cada teste recebe um banco SQLite temporário isolado via fixture `tmp_path` do pytest, então não tem estado compartilhado entre testes.

---

Agora para a parte divertida que foi o desenvolvimento usando essa arquitetura proposta pelo Clean Code.

Comecei pelo `domain.py` porque precisava definir o que era uma figurinha antes de qualquer outra coisa, e achei melhor começar pela camada mais interna mesmo. Pensei nos campos de `id`, o `numero` da figurinha no álbum, o `tipo` (que tive que pesquisar quais tipos de figurinha da copa existem, porque infelizmente não acompanho o tal do fut, e as unicas coisas que sei sobre algo similar seria pokemon e mtg) e a `posicao` do jogador (que também tive que pesquisar). Decidi também guardar `created_at` e `updated_at`. Para representar os valores fixos de tipo e posição usei `Enum`. Criei a classe `Figurinha` como um `BaseModel` do Pydantic, que é o formato que o FastAPI sabe serializar para JSON automaticamente. Por último adicionei uma exceção customizada `FigurinhaNotFoundError` para usar quando uma figurinha buscada por ID não existir.

Com o domain definido, fui para o `repository.py`. Usei SQLite com o módulo `sqlite3` que já vem no Python, então não precisei instalar servidor nenhum nem dependência extra. A primeira coisa que eu fiz foi como criar a tabela: coloquei a criação no `__init__` da classe com `CREATE TABLE IF NOT EXISTS`, então ela é criada automaticamente quando a aplicação inicia pela primeira vez, sem precisar de nenhum script separado, já que eu odeio ter que rodar vários comando pra cada coisa.

Escrevi o método `create` e já deu b.o . O SQLite não retorna o registro criado depois de um `INSERT`, só devolve o cursor. Então pesquisei sobre e vi que dá para pegar o `id` gerado pelo banco via `cursor.lastrowid`, e aí fiz um `SELECT` logo em seguida para retornar o objeto completo. Parece redundante fazer dois acessos ao banco (também achei), mas pelo menos garante que o que a API devolve é o que ficou salvo, e foi a melhor forma que achei e que funciona, apesar de não achar a solução mais elegante.

Para o `find_all` precisei lidar com filtros opcionais de posição e tipo. Resolvi com if/else mesmo, então se vieram os dois filtros, filtra pelos dois; se veio só um, filtra pelo um; se não veio nenhum, retorna tudo. No `find_by_id` decidi levantar o `FigurinhaNotFoundError` que defini no domain quando o id não existe. Nos métodos `update` e `delete` chamei `find_by_id` no começo para verificar se o registro existe antes de tentar modificar ou apagar, porque se o ID não existir, seguindo o método Clean Code, exige um erro explícito, não uma operação silenciosa que não faz nada quando da erro, que mentalmente fui pensando ao longo do desenvolvimento, que o código precisa gritar, e eu que não iria fazer um código manso que não faz nada quando pisam nele.

Com o repository funcionando, escrevi o `service.py`. Criei um método `_valida_campos` que é chamado tanto no `create` quanto no `update`, para não repetir a mesma validação nos dois lugares. Dentro dele, verifico se os campos obrigatórios estão preenchidos e valido os enums. Para validar o enum fiz assim: tentei criar `TipoFigurinha(tipo)` dentro de um `try/except`, e se o Python levantar um `ValueError` é porque o valor não é válido, aí eu capturo e passo com uma mensagem mais clara (é pra gritar mas é pra gritar bonito). Funcionou bem e evitou ter que manter uma lista separada dos valores aceitos.

O último arquivo foi o `handler.py`, que define as rotas HTTP. Usei `APIRouter` do FastAPI e uma função `create_router` que recebe o service e devolve o router configurado. As funções de rota dentro têm acesso ao service pelo escopo, então não precisei de variável global nenhuma (amém).

Tive um problema específico aqui, já que no modelo de request coloquei todos os campos como `Optional[str]` em vez de usar os tipos do enum diretamente. Fiz isso porque testei com o enum e o Pydantic devolvia um erro `422` com um formato de body próprio dele quando o valor era inválido. O enunciado esperava que erros de validação retornassem `400` com `{"detail": "..."}`, então preferi manter tudo como string opcional e deixar a validação acontecer no Service, já que é onde consigo delegar o controle do o que acontece mesmo, então fica mais fácil e funciona (amém 2). Para retornar erros HTTP usei `HTTPException`, que é o padrão do FastAPI.

Para fechar, conectei tudo no `main.py`:

```python
repo = FigurinhaRepository("figurinhas.db")
service = FigurinhaService(repo)
app = FastAPI()
app.include_router(create_router(service))
```

A API expõe seis endpoints:

| Método | Rota            | Descrição                               |
|--------|-----------------|-----------------------------------------|
| POST   | /figurinha      | Cria uma nova figurinha                 |
| GET    | /figurinha      | Lista todas (filtros: ?posicao= ?tipo=) |
| GET    | /figurinha/{id} | Busca por ID                            |
| PUT    | /figurinha/{id} | Atualiza uma figurinha existente        |
| DELETE | /figurinha/{id} | Remove uma figurinha                    |
| GET    | /booster        | Abre um pacote aleatório de figurinhas  |

Os valores aceitos para `tipo` são `comum`, `brilhante`, `legends_ouro`, `legends_prata` e `legends_bronze`. Para `posicao` são `Goleiro`, `Zagueiro`, `Meio-campista` e `Atacante`. Passar um valor fora desses retorna `400`. Buscar ou modificar um ID que não existe retorna `404`.

O `/booster` retorna no máximo 15 figurinhas sorteadas aleatoriamente do banco, respeitando os limites por tipo definidos por mim com meu pouco conhecimento de booster packs: no máximo 1 `legends_ouro`, 2 `legends_prata` e 3 `legends_bronze` por pacote, e nenhuma figurinha repete mais do que 2 vezes. Fiz com que você possa receber entre 1-15, então tem como ser scammado quando você abre um booster, dependendo da quantidade de figurinhas salvas no banco.

Alguns exemplos de uso que usei:

```bash
# criar
curl -s -X POST http://localhost:8000/figurinha \
  -H "Content-Type: application/json" \
  -d '{"numero": "BRA 15", "tipo": "comum", "posicao": "Atacante"}'

# listar filtrando por posição
curl -s "http://localhost:8000/figurinha?posicao=Atacante"

# buscar por ID
curl -s http://localhost:8000/figurinha/1

# atualizar
curl -s -X PUT http://localhost:8000/figurinha/1 \
  -H "Content-Type: application/json" \
  -d '{"numero": "BRA 15", "tipo": "brilhante", "posicao": "Atacante"}'

# deletar (retorna 204 sem body)
curl -s -o /dev/null -w "%{http_code}" -X DELETE http://localhost:8000/figurinha/1

# abrir um booster
curl -s http://localhost:8000/booster
```