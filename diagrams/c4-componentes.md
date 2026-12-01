# C4 — Componentes do ReservaFácil

## Escopo

Diagrama de componentes do **backend real** do ReservaFácil, após a integração de State, Strategy, Observer e SQLite. É um monolito modular, sem frontend e sem fila de mensagens.

```mermaid
C4Component
    title ReservaFacil - Componentes do Backend

    Container_Boundary(backend, "Backend FastAPI") {
        Component(rotas, "Rotas HTTP", "FastAPI", "Usuarios, salas, reservas e health")
        Component(composicao, "Composicao de dependencias", "Python", "Repositorio, politicas e observadores")
        Component(servico, "ServicoReservas", "Application", "Cria, cancela, conclui e consulta reservas")
        Component(dominio, "Modelos e State", "Domain", "Entidades e transicoes de status")
        Component(politicas, "Politicas Strategy", "Domain", "Duracao, limite e antecedencia")
        Component(repositorios, "Repositorios SQLite", "Infrastructure", "Persistencia e controle transacional")
        Component(publicador, "Publicador de eventos", "Observer", "Distribui eventos em memoria")
        Component(log, "Observador de log", "Logging", "Emite logs estruturados")
        Component(notificacao, "Observador de notificacao", "Observer", "Guarda mensagens em memoria")
    }

    Rel(rotas, composicao, "Obtem dependencias")
    Rel(rotas, servico, "Executa casos de uso")
    Rel(composicao, repositorios, "Configura")
    Rel(composicao, politicas, "Registra")
    Rel(composicao, publicador, "Registra observadores")
    Rel(servico, dominio, "Utiliza regras de estado")
    Rel(servico, politicas, "Valida conforme contrato")
    Rel(servico, repositorios, "Persiste via contratos")
    Rel(servico, publicador, "Publica eventos")
    Rel(publicador, log, "Notifica")
    Rel(publicador, notificacao, "Notifica")
```

O arquivo SQLite não é um serviço remoto: ele está no mesmo ambiente de execução. As rotas HTTP e os demais componentes são partes do mesmo processo FastAPI.

## Evidências por camada

| Camada | Código | Responsabilidade |
|---|---|---|
| API | [`app/api/reservas.py`](../app/api/reservas.py), [`app/api/dependencies.py`](../app/api/dependencies.py) | Rotas, tradução de erros e composição |
| Application | [`app/application/servico_reservas.py`](../app/application/servico_reservas.py) | Casos de uso e publicação de eventos |
| Domain | [`app/domain/modelos.py`](../app/domain/modelos.py), [`app/domain/estados_reserva.py`](../app/domain/estados_reserva.py) | Entidades e State |
| Domain | [`app/domain/politicas_reserva.py`](../app/domain/politicas_reserva.py) | Políticas Strategy |
| Infrastructure | [`app/infrastructure/repositorios/repositorio_reservas_sqlite.py`](../app/infrastructure/repositorios/repositorio_reservas_sqlite.py) | Transações e SQL |
| Infrastructure | [`app/infrastructure/publicador_eventos.py`](../app/infrastructure/publicador_eventos.py) | Distribuição de eventos Observer |
| Infrastructure | [`app/infrastructure/observador_log.py`](../app/infrastructure/observador_log.py), [`app/infrastructure/observador_notificacao.py`](../app/infrastructure/observador_notificacao.py) | Observadores concretos |

**Benefício:** responsabilidades claras e troca de implementações por contratos. **Custo:** mais arquivos e indireção, com Observer síncrono e persistência SQLite local. Consulte [ADR-0001](../adrs/0001-estrutura-geral.md) e [ADR-0004](../adrs/0004-observer-e-observabilidade.md).
