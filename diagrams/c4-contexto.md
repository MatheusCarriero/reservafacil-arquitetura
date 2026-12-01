# C4 — Contexto do ReservaFácil

## Visão de contexto

Este diagrama mostra o ReservaFácil e as pessoas que interagem com ele. O sistema não possui frontend neste momento, então a interação acontece por requisições HTTP à API (documentação automática em `/docs`).

```mermaid
C4Context
    title ReservaFacil - Contexto do Sistema

    Person(usuario, "Usuario da API", "Cadastra usuarios e salas e realiza reservas por requisicoes HTTP")
    Person(operador, "Operador", "Acompanha a saude da aplicacao e le os logs")

    System(reservafacil, "ReservaFacil", "Sistema de gerenciamento de reservas de salas")

    Rel(usuario, reservafacil, "Usa", "HTTP / JSON")
    Rel(operador, reservafacil, "Consulta a saude", "GET /health e GET /health/detalhes")
    Rel(reservafacil, operador, "Emite logs estruturados", "JSON no stderr")
```

## Estado atual

- A aplicação FastAPI e o `GET /health` existem desde o PR #1.
- As rotas de cadastros e reservas já estão disponíveis na API (PRs #13 e #19). O padrão State e o armazenamento SQLite de reservas também estão integrados (PRs #17 e #18).
- Os logs estruturados em JSON são ativados na inicialização da aplicação (PR #11), e `GET /health/detalhes` está registrado na aplicação (PR #12).

## Evidências

Rota de cadastro de usuários — arquivo `app/api/usuarios.py`

Link permanente: [app/api/usuarios.py, linhas 11-11](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/363820cbcfd505255cb8ca1fa9447065a025990f/app/api/usuarios.py#L11)

Rota de cadastro de salas — arquivo `app/api/salas.py`

Link permanente: [app/api/salas.py, linhas 10-10](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/363820cbcfd505255cb8ca1fa9447065a025990f/app/api/salas.py#L10)

Logs em JSON ativados na inicialização — arquivo `app/main.py`

```python
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    configurar_logging()
    obter_database().inicializar()
    yield
```

Link permanente: [app/main.py, linhas 14-17](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/363820cbcfd505255cb8ca1fa9447065a025990f/app/main.py#L14-L17)

Rotas de reservas integradas — [serviço e API, PR #19](https://github.com/MatheusCarriero/reservafacil-arquitetura/pull/19).

Rota de health detalhado registrada — arquivo `app/main.py`

```python
app.include_router(saude_router)
```

Link permanente: [app/main.py, linhas 35-35](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/363820cbcfd505255cb8ca1fa9447065a025990f/app/main.py#L35)
