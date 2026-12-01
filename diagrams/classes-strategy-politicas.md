# Classes — padrão Strategy das políticas de reserva

**Padrão:** Strategy (comportamental), conforme o catálogo do Refactoring Guru.

**Problema:** as regras de uso das salas (duração máxima, limite de reservas por usuário e antecedência máxima) mudam com frequência, e novas regras podem surgir. Sem o padrão, cada regra seria um `if` dentro do `ServicoReservas`, e toda mudança exigiria alterar o serviço.

As decisões estão descritas no [ADR-0005](../adrs/0005-politicas-reserva-strategy.md).

## Diagrama de classes

```mermaid
classDiagram
    class PoliticaReserva {
        <<interface>>
        +validar(solicitacao, contexto) None
    }

    class PoliticaDuracaoMaxima {
        +timedelta duracao_maxima
        +validar(solicitacao, contexto) None
    }

    class PoliticaLimiteReservasAtivas {
        +int limite
        +validar(solicitacao, contexto) None
    }

    class PoliticaAntecedenciaMaxima {
        +timedelta antecedencia_maxima
        -relogio
        +validar(solicitacao, contexto) None
    }

    class ServicoReservas {
        -tuple~PoliticaReserva~ politicas
        +criar(solicitacao) Reserva
        -validador_de_politicas(solicitacao)
    }

    class RepositorioReservas {
        <<interface>>
        +criar_se_disponivel(solicitacao, validar_contexto) int
    }

    class SolicitacaoReserva {
        +int usuario_id
        +int sala_id
        +datetime inicio
        +datetime fim
    }

    class ContextoPoliticaReserva {
        +int quantidade_reservas_ativas_usuario
    }

    class obter_politicas_reserva {
        <<funcao de composicao>>
    }

    PoliticaReserva <|.. PoliticaDuracaoMaxima
    PoliticaReserva <|.. PoliticaLimiteReservasAtivas
    PoliticaReserva <|.. PoliticaAntecedenciaMaxima
    ServicoReservas o-- "0..*" PoliticaReserva : aplica
    ServicoReservas --> RepositorioReservas : criar_se_disponivel
    PoliticaReserva ..> SolicitacaoReserva
    PoliticaReserva ..> ContextoPoliticaReserva
    obter_politicas_reserva ..> PoliticaDuracaoMaxima : cria
    obter_politicas_reserva ..> PoliticaLimiteReservasAtivas : cria
    obter_politicas_reserva ..> PoliticaAntecedenciaMaxima : cria
```

| Papel no padrão | Classe | Arquivo |
|---|---|---|
| Estratégia (interface) | `PoliticaReserva` | `app/domain/contratos.py` |
| Estratégias concretas | `PoliticaDuracaoMaxima`, `PoliticaLimiteReservasAtivas`, `PoliticaAntecedenciaMaxima` | `app/domain/politicas_reserva.py` |
| Contexto | `ServicoReservas` | `app/application/servico_reservas.py` |
| Cliente que escolhe as estratégias | `obter_politicas_reserva()` | `app/api/dependencies.py` |

O "contexto" do padrão Strategy é o `ServicoReservas`. Ele não deve ser confundido com o `ContextoPoliticaReserva`, que é apenas o dado entregue às políticas: a quantidade de reservas ativas do usuário.

## Sequência da validação

```mermaid
sequenceDiagram
    participant Servico as ServicoReservas
    participant Repo as RepositorioReservasSQLite
    participant BD as SQLite
    participant P as PoliticaReserva (cada uma)

    Servico->>Repo: criar_se_disponivel(solicitacao, validar_contexto)
    Repo->>BD: BEGIN IMMEDIATE
    Repo->>BD: COUNT reservas ativas do usuário
    Repo->>Servico: validar_contexto(contexto)
    loop para cada política configurada
        Servico->>P: validar(solicitacao, contexto)
    end
    alt alguma política recusa
        P-->>Repo: ReservaRejeitadaPorPoliticaError
        Repo->>BD: ROLLBACK
        Repo-->>Servico: exceção (API responde 422)
    else todas aceitam
        Repo->>BD: verificar conflito e INSERT
        Repo->>BD: COMMIT
    end
```

## Benefícios e custos

**Benefícios:**

- Uma nova regra é uma nova classe registrada em `obter_politicas_reserva()`, sem alterar o `ServicoReservas`.
- Cada regra é testada isoladamente.
- As regras podem ser combinadas ou trocadas, por exemplo regras diferentes em testes ou em outro ambiente.

**Custos:**

- Mais classes para regras que, isoladamente, caberiam em poucas linhas.
- Mais indireção: a lista de regras ativas fica em `dependencies.py`, e não no serviço.
- As políticas rodam com o banco bloqueado para escrita, então precisam ser rápidas.
