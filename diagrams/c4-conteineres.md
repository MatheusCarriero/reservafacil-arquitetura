# C4 — Contêineres do ReservaFácil

## Visão de contêineres

O ReservaFácil é um **monolito modular em camadas**, portanto a aplicação é um único contêiner de execução (a API) mais o arquivo do banco SQLite.

```mermaid
C4Container
    title ReservaFacil - Conteineres

    Person(usuario, "Usuario da API", "Cadastra usuarios e salas e realiza reservas")
    Person(operador, "Operador", "Acompanha a saude da aplicacao e le os logs")

    System_Boundary(sistema, "ReservaFacil") {
        Container(api, "API ReservaFacil", "Python / FastAPI", "Monolito modular em camadas: api, application, domain e infrastructure")
        ContainerDb(banco, "Banco de dados", "SQLite", "Persistencia de usuarios, salas e reservas")
    }

    Rel(usuario, api, "Usa", "HTTP / JSON")
    Rel(operador, api, "Consulta a saude", "GET /health e GET /health/detalhes")
    Rel(api, banco, "Le e grava", "SQL")
    Rel(api, operador, "Emite logs estruturados", "JSON no stderr")
```

## Estado atual

- A API (`app/main.py`) e o `GET /health` existem desde o PR #1.
- A persistência SQLite já contempla usuários, salas e reservas. O serviço e as rotas de reservas foram integrados no PR #19, usando o repositório de reservas do PR #18.
- O serviço publica eventos de criação e cancelamento (PR #19), consumidos **dentro** do mesmo contêiner por observadores em memória (PRs #9 e #10). A API registra o observador de log; o de notificações internas ainda não é registrado. Não há fila nem serviço externo.
- Os logs saem pelo `StreamHandler` do módulo `logging`, que por padrão escreve em `stderr`, e são ativados na inicialização da aplicação.
- O health check detalhado ainda não verifica o banco de dados.

## Evidências

Persistência SQLite — arquivo `app/infrastructure/database.py`

Link permanente: [app/infrastructure/database.py, linhas 1-1](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/363820cbcfd505255cb8ca1fa9447065a025990f/app/infrastructure/database.py#L1)

Publicação de eventos em memória — arquivo `app/infrastructure/publicador_eventos.py`

```python
self._observadores: list[ObservadorReserva] = []
```

Link permanente: [app/infrastructure/publicador_eventos.py, linhas 11-11](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/363820cbcfd505255cb8ca1fa9447065a025990f/app/infrastructure/publicador_eventos.py#L11)

Saída dos logs em `StreamHandler` com `FormatadorJson` — arquivo `app/infrastructure/logging_config.py`

Link permanente: [app/infrastructure/logging_config.py, linhas 29-30](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/363820cbcfd505255cb8ca1fa9447065a025990f/app/infrastructure/logging_config.py#L29-L30)

Logs ativados na inicialização — arquivo `app/main.py`

```python
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    configurar_logging()
    obter_database().inicializar()
    yield
```

Link permanente: [app/main.py, linhas 14-17](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/363820cbcfd505255cb8ca1fa9447065a025990f/app/main.py#L14-L17)
