# Classes — padrão State da reserva

**Padrão:** State (comportamental), conforme o catálogo do Refactoring Guru.

**Problema:** o que pode ser feito com uma reserva depende da situação dela. Uma reserva ativa pode ser cancelada antes do início ou concluída após o fim. Já uma reserva cancelada ou concluída não aceita nenhuma transição. Sem o padrão, essas regras ficariam em condicionais sobre o status, repetidas no serviço e nas rotas.

As decisões estão descritas no [ADR-0003](../adrs/0003-servico-reservas-e-state.md).

## Diagrama de classes

```mermaid
classDiagram
    class Reserva {
        +int id
        +int usuario_id
        +int sala_id
        +datetime inicio
        +datetime fim
        +StatusReserva status
        +estado() EstadoReserva
        +cancelar(agora) Reserva
        +concluir(agora) Reserva
    }

    class EstadoReserva {
        <<abstract>>
        +StatusReserva status
        +cancelar(reserva, agora) Reserva
        +concluir(reserva, agora) Reserva
    }

    class EstadoAtiva {
        +cancelar(reserva, agora) Reserva
        +concluir(reserva, agora) Reserva
    }

    class EstadoCancelada
    class EstadoConcluida

    class StatusReserva {
        <<enumeration>>
        ATIVA
        CANCELADA
        CONCLUIDA
    }

    class ServicoReservas {
        +cancelar(reserva_id) Reserva
        +concluir(reserva_id) Reserva
    }

    Reserva --> EstadoReserva : delega transições
    Reserva --> StatusReserva
    EstadoReserva <|-- EstadoAtiva
    EstadoReserva <|-- EstadoCancelada
    EstadoReserva <|-- EstadoConcluida
    ServicoReservas --> Reserva : usa
```

- **Contexto:** `Reserva`, em `app/domain/modelos.py`.
- **Estado:** `EstadoReserva`, em `app/domain/estados_reserva.py`. Bloqueia todas as transições por padrão.
- **Estados concretos:** `EstadoAtiva`, `EstadoCancelada` e `EstadoConcluida`.

A reserva é imutável (`frozen=True`). Por isso, cada transição devolve uma nova `Reserva` com o novo status, em vez de alterar o objeto atual.

## Diagrama de estados

```mermaid
stateDiagram-v2
    [*] --> ativa : criar (horário livre)
    ativa --> cancelada : cancelar (antes do início)
    ativa --> concluida : concluir (após o fim)
    cancelada --> [*]
    concluida --> [*]
```

## Benefícios e custos

**Benefícios:**

- As regras de cada estado ficam em uma única classe.
- Um novo estado é adicionado com uma nova classe, sem alterar as transições dos estados já existentes.
- A transição inválida é bloqueada no domínio, seja qual for a camada que a chamou.

**Custos:**

- Mais classes para um conjunto pequeno de estados.
- Um nível extra de indireção: `ServicoReservas` → `Reserva` → `EstadoReserva`.
