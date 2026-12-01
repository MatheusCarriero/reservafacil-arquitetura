# Diagrama de classes — padrão Observer

## Problema e implementação

Ao criar ou cancelar uma reserva, o serviço precisa comunicar a mudança a consumidores independentes sem conhecer as implementações de logging ou notificação. O padrão **Observer** permite registrar observadores e publicar um evento para cada um.

```mermaid
classDiagram
    direction LR

    class PublicadorEventosReserva {
        <<interface>>
        +registrar(observador) None
        +publicar(evento) None
    }
    class ObservadorReserva {
        <<interface>>
        +notificar(evento) None
    }
    class PublicadorEventosEmMemoria {
        -_observadores list
        +registrar(observador) None
        +publicar(evento) None
    }
    class ObservadorLogReserva {
        +notificar(evento) None
    }
    class ObservadorNotificacaoInterna {
        -_notificacoes list
        +notificar(evento) None
        +notificacoes tuple
    }
    class EventoReserva {
        +tipo TipoEventoReserva
        +reserva_id int
        +usuario_id int
        +sala_id int
        +ocorrido_em datetime
    }
    class ServicoReservas {
        +criar(solicitacao) Reserva
        +cancelar(reserva_id) Reserva
    }

    PublicadorEventosReserva <|.. PublicadorEventosEmMemoria
    ObservadorReserva <|.. ObservadorLogReserva
    ObservadorReserva <|.. ObservadorNotificacaoInterna
    ServicoReservas --> PublicadorEventosReserva : publica
    PublicadorEventosEmMemoria o-- ObservadorReserva : registra
    PublicadorEventosEmMemoria ..> EventoReserva : distribui
```

As interfaces são contratos `Protocol` do domínio (`app/domain/contratos.py`). A composição das duas implementações concretas ocorre em `app/api/dependencies.py`.

## Sequência simplificada

```mermaid
sequenceDiagram
    autonumber
    participant S as ServicoReservas
    participant P as PublicadorEventosEmMemoria
    participant L as ObservadorLogReserva
    participant N as ObservadorNotificacaoInterna
    S->>P: publicar(EventoReserva)
    P->>L: notificar(evento)
    L-->>P: registro de log
    P->>N: notificar(evento)
    N-->>P: mensagem em memória
    P-->>S: entrega concluída
```

O publicador captura falhas individuais e continua notificando outros observadores; a entrega é síncrona. Não há broker, durabilidade de eventos, e-mail ou API de consulta das notificações. Cada reinício perde as mensagens armazenadas.

## Evidências

- [Contratos `Protocol` de publicador e observador](../app/domain/contratos.py).
- [Serviço que publica eventos](../app/application/servico_reservas.py).
- [Implementação do publicador](../app/infrastructure/publicador_eventos.py).
- [Observador de log](../app/infrastructure/observador_log.py).
- [Observador de notificação interna](../app/infrastructure/observador_notificacao.py).
- [Composição da aplicação](../app/api/dependencies.py).
- [Teste de integração da API](../tests/test_integracao_notificacoes.py).
- [ADR-0004 — decisão e trade-offs](../adrs/0004-observer-e-observabilidade.md).
