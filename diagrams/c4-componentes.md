
# C4 — Componentes do ReservaFácil

## Estado atual da arquitetura

Este diagrama representa os componentes já criados
na branch `feat/arquitetura-contratos`.

```mermaid
C4Component
    title ReservaFácil - Componentes atuais do Backend

    Container_Boundary(backend, "Backend ReservaFácil") {
        Component(api, "Aplicação FastAPI", "Python / FastAPI", "Inicializa a API em app/main.py")

        Component(health, "Health Check", "FastAPI", "Disponibiliza GET /health")

        Component(modelos, "Modelos do Domínio", "Python / dataclasses", "Usuario, Sala, SolicitacaoReserva e ContextoPoliticaReserva")

        Component(contratos, "Contratos do Domínio", "Python / Protocol", "Interfaces de repositórios, políticas e eventos")

        Component(eventos, "Eventos de Reserva", "Python", "Tipos e dados dos eventos de reserva")
    }

    Rel(api, health, "chamada", "HTTP interno")
    Rel(contratos, modelos, "chamada", "Referências de tipos Python")
    Rel(contratos, eventos, "chamada", "Referências de tipos Python")
```

## Componentes previstos

Ainda serão implementados pelos demais integrantes:

- API de cadastros de usuários e salas.
- Serviços de aplicação para reservas.
- Repositórios concretos de SQLite.
- Políticas de reserva com Strategy.
- Controle de estados com State.
- Publicador e observadores de eventos.

Esses componentes serão incorporados ao diagrama
conforme seus respectivos Pull Requests forem integrados.

## Evidências iniciais

- `app/main.py`
- `app/domain/modelos.py`
- `app/domain/contratos.py`
- `app/domain/eventos.py`

Os links permanentes para o código serão adicionados
após a revisão e integração dos Pull Requests.
