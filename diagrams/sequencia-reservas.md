# Sequência — criar e cancelar reserva

Fluxos centrais da Issue #4. As decisões estão descritas no [ADR-0003](../adrs/0003-servico-reservas-e-state.md). A avaliação das políticas dentro da transação foi definida no [ADR-0005](../adrs/0005-politicas-reserva-strategy.md) (Issue #5).

## Criar reserva

```mermaid
sequenceDiagram
    autonumber
    actor Cliente
    participant API as API FastAPI<br/>app/api/reservas.py
    participant Servico as ServicoReservas<br/>app/application
    participant Usuarios as RepositorioUsuarios
    participant Salas as RepositorioSalas
    participant Politicas as PoliticaReserva (0..n)
    participant Reservas as RepositorioReservasSQLite
    participant BD as SQLite
    participant Publicador as PublicadorEventosReserva

    Cliente->>API: POST /reservas
    API->>Servico: criar(solicitacao)
    Servico->>Servico: validar período e converter para UTC
    alt período inválido ou no passado
        Servico-->>API: HorarioReservaInvalidoError
        API-->>Cliente: 422
    end
    Servico->>Usuarios: obter(usuario_id)
    Servico->>Salas: obter(sala_id)
    alt usuário ou sala inexistente
        Servico-->>API: RecursoNaoEncontradoError
        API-->>Cliente: 404
    else sala inativa
        Servico-->>API: SalaInativaError
        API-->>Cliente: 409
    end
    Servico->>Reservas: criar_se_disponivel(solicitacao, validar_contexto)
    Reservas->>BD: BEGIN IMMEDIATE
    Reservas->>BD: COUNT reservas ativas do usuário
    Reservas->>Politicas: validar(solicitacao, contexto) via validar_contexto
    alt política rejeita
        Reservas->>BD: ROLLBACK
        Reservas-->>Servico: ReservaRejeitadaPorPoliticaError
        Servico-->>API: ReservaRejeitadaPorPoliticaError
        API-->>Cliente: 422
    end
    Reservas->>BD: SELECT conflito (status <> 'cancelada')
    alt horário ocupado
        Reservas-->>Servico: None
        Servico-->>API: ConflitoHorarioError
        API-->>Cliente: 409
    else horário livre
        Reservas->>BD: INSERT reserva 'ativa' e COMMIT
        Reservas-->>Servico: reserva_id
        Servico->>Publicador: publicar(reserva.criada)
        Servico-->>API: Reserva
        API-->>Cliente: 201
    end
```

## Cancelar reserva

```mermaid
sequenceDiagram
    autonumber
    actor Cliente
    participant API as API FastAPI
    participant Servico as ServicoReservas
    participant Reservas as RepositorioReservasSQLite
    participant Reserva as Reserva
    participant Estado as EstadoReserva
    participant Publicador as PublicadorEventosReserva

    Cliente->>API: POST /reservas/{id}/cancelamento
    API->>Servico: cancelar(reserva_id)
    Servico->>Reservas: obter(reserva_id)
    alt reserva inexistente
        Servico-->>API: ReservaNaoEncontradaError
        API-->>Cliente: 404
    end
    Servico->>Reserva: cancelar(agora)
    Reserva->>Estado: cancelar(reserva, agora)
    alt estado não permite (cancelada, concluída ou já iniciada)
        Estado-->>Servico: TransicaoReservaInvalidaError
        Servico-->>API: TransicaoReservaInvalidaError
        API-->>Cliente: 409
    else estado ativa e antes do início
        Estado-->>Servico: Reserva 'cancelada'
        Servico->>Reservas: atualizar_status(id, ativa, cancelada)
        alt alterada por outra operação
            Reservas-->>Servico: False
            Servico-->>API: TransicaoReservaInvalidaError
            API-->>Cliente: 409
        else atualizada
            Reservas-->>Servico: True
            Servico->>Publicador: publicar(reserva.cancelada)
            Servico-->>API: Reserva
            API-->>Cliente: 200
        end
    end
```
