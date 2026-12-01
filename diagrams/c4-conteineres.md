# C4 — Contêineres do ReservaFácil

## Visão de contêineres

O ReservaFácil é um **monolito modular em camadas**, portanto a aplicação é um único contêiner de execução (a API) mais o arquivo do banco SQLite.

```
C4Container
    title ReservaFacil - Conteineres

    Person(usuario, "Usuario da API", "Cadastra usuarios e salas e, futuramente, realiza reservas")
    Person(operador, "Operador", "Acompanha a saude da aplicacao e le os logs")

    System_Boundary(sistema, "ReservaFacil") {
        Container(api, "API ReservaFacil", "Python / FastAPI", "Monolito modular em camadas: api, application, domain e infrastructure")
        ContainerDb(banco, "Banco de dados", "SQLite", "Persistencia de usuarios e salas (reservas previstas)")
    }

    Rel(usuario, api, "Usa", "HTTP / JSON")
    Rel(operador, api, "Consulta a saude", "GET /health e GET /health/detalhes")
    Rel(api, banco, "Le e grava", "SQL")
    Rel(api, operador, "Emite logs estruturados", "JSON no stderr")
```

## Estado atual

- A API (`app/main.py`) e o `GET /health` existem desde o PR #1.
- A persistência SQLite e os cadastros de usuários e salas já existem (Integrante 2). As reservas ainda não são persistidas.
- Os eventos de reserva são publicados e consumidos **dentro** do mesmo contêiner, em memória (PRs #9 e #10). Não há fila, serviço externo nem outro processo envolvido.
- Os logs saem pelo `StreamHandler` do módulo `logging`, que por padrão escreve em `stderr`, e são ativados na inicialização da aplicação.
- O health check detalhado ainda não verifica o banco de dados.

## Evidências

Persistência SQLite — arquivo `app/infrastructure/database.py`

Link permanente: {{LINK:E12}}

Publicação de eventos em memória — arquivo `app/infrastructure/publicador_eventos.py`

```python
self._observadores: list[ObservadorReserva] = []
```

Link permanente: {{LINK:E2}}

Saída dos logs em `StreamHandler` com `FormatadorJson` — arquivo `app/infrastructure/logging_config.py`

Link permanente: {{LINK:E13}}

Logs ativados na inicialização — arquivo `app/main.py`

```python
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    configurar_logging()
    obter_database().inicializar()
    yield
```

Link permanente: {{LINK:E8}}
