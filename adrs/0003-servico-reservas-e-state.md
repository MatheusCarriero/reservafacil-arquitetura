# ADR-0003 — Serviço de reservas na camada Application e estados com State

## Status

Proposto — aguardando revisão no Pull Request da Issue #4.

## Contexto

O ReservaFácil precisa criar, consultar e cancelar reservas de salas sem permitir dois usos da mesma sala no mesmo período.

As regras envolvem várias partes do sistema ao mesmo tempo: usuário e sala precisam existir, a sala precisa estar ativa, o período precisa ser válido, o horário não pode estar ocupado, as políticas de negócio (Issue #5) precisam ser respeitadas e os observadores de eventos (Issue #6) precisam ser avisados.

Além disso, uma reserva muda de situação ao longo do tempo. Sem uma organização explícita, as regras de "o que pode ser feito com uma reserva" tenderiam a se espalhar em condicionais `if status == ...` nas rotas e no serviço.

Por fim, duas requisições podem chegar ao mesmo tempo para a mesma sala e o mesmo horário. Uma verificação seguida de uma inserção, feita em duas etapas independentes, permitiria que as duas encontrassem o horário livre e fossem gravadas.

## Decisão

### 1. Serviço de reservas na camada Application

Criar `ServicoReservas` em `app/application/`, responsável por coordenar os casos de uso de reserva. O serviço:

- depende apenas dos contratos do domínio (`RepositorioReservas`, `RepositorioUsuarios`, `RepositorioSalas`, `PoliticaReserva` e `PublicadorEventosReserva`), recebidos pelo construtor;
- recebe o relógio por injeção, para que as regras de horário sejam testáveis sem depender da hora real;
- publica `reserva.criada` e `reserva.cancelada` somente depois de a operação ser gravada.

As rotas HTTP (`app/api/reservas.py`) apenas convertem a requisição, chamam o serviço e traduzem as exceções do domínio em códigos HTTP.

### 2. Regras de horário e conflito

- Início e fim precisam informar o fuso horário. Os horários são convertidos para UTC antes de serem gravados.
- O início deve ser anterior ao fim, e não é possível reservar horários passados.
- Há conflito quando `inicio_existente < fim_novo` e `fim_existente > inicio_novo`. Por isso, reservas consecutivas (uma termina às 11h e outra começa às 11h) são permitidas.
- Reservas canceladas liberam o horário.
- A consulta de disponibilidade informa apenas se há reserva no período. Ela não verifica se a sala está ativa; essa regra é aplicada na criação, que recusa salas inativas com 409.

### 3. Estados da reserva com o padrão State

Cada estado é uma classe em `app/domain/estados_reserva.py`:

| Estado | Cancelar | Concluir |
|---|---|---|
| `ativa` | Permitido somente antes do início | Permitido somente após o fim |
| `cancelada` | Bloqueado | Bloqueado |
| `concluida` | Bloqueado | Bloqueado |

A entidade `Reserva` delega `cancelar()` e `concluir()` ao objeto de estado correspondente ao seu status. A classe base `EstadoReserva` bloqueia todas as transições por padrão. Cada estado sobrescreve apenas o que permite.

### 4. Proteção contra reservas simultâneas

`RepositorioReservasSQLite.criar_se_disponivel` abre a transação com `BEGIN IMMEDIATE`, que obtém o bloqueio de escrita do SQLite antes da consulta de conflito. A consulta e a inserção acontecem dentro da mesma transação, e uma segunda solicitação simultânea só faz a verificação depois que a primeira foi gravada.

As mudanças de estado usam atualização condicional (`UPDATE ... WHERE id = ? AND status = ?`). Se outra operação alterou a reserva entre a leitura e a gravação, nenhuma linha é atualizada e o serviço recusa a transição.

### 5. Códigos HTTP

| Situação | Código |
|---|---|
| Reserva criada | 201 |
| Usuário, sala ou reserva inexistente | 404 |
| Horário em conflito, sala inativa ou transição inválida | 409 |
| Período inválido, data sem fuso horário ou política rejeitada | 422 |

## Alternativas consideradas

### Regras de reserva diretamente nas rotas FastAPI

Descartada porque misturaria HTTP, regras de negócio e persistência, contrariando o ADR-0001. Também dificultaria testar as regras sem subir a API.

### Status controlado por condicionais no serviço

Descartada porque cada nova operação ou novo estado exigiria alterar vários `if/elif` espalhados. Com State, um novo estado é uma nova classe, e as regras de cada estado ficam em um único lugar.

### Verificar conflito e inserir em transações separadas

Descartada porque, sob concorrência, duas requisições podem verificar o mesmo horário livre antes de qualquer uma gravar. O teste de concorrência falhou em 13 de 15 execuções quando o `BEGIN IMMEDIATE` foi removido.

### Restrição de exclusão no banco de dados

Descartada porque o SQLite não oferece restrição nativa de sobreposição de intervalos, como o `EXCLUDE` do PostgreSQL. Um gatilho resolveria, mas espalharia regra de negócio no esquema e exigiria migração da tabela já existente.

## Consequências positivas

- As regras de reserva ficam em um único serviço, testável com repositórios reais e banco temporário.
- O serviço depende de abstrações, o que permite plugar as políticas Strategy da Issue #5 sem alterar o seu código.
- Transições inválidas são bloqueadas no domínio, independentemente de quem chama.
- Conflitos são impedidos mesmo com requisições simultâneas.
- Horários em fusos diferentes são comparados corretamente, porque tudo é gravado em UTC.

## Consequências negativas

- Mais classes e um nível extra de indireção: para entender um cancelamento é preciso olhar a entidade, o estado e o serviço.
- `BEGIN IMMEDIATE` serializa as criações de reserva. Em alta concorrência, as requisições esperam umas pelas outras e podem falhar após o tempo limite de bloqueio do SQLite (5 segundos por padrão).
- As políticas de negócio são avaliadas antes da transação de criação. Uma política que dependa de contagem (por exemplo, limite de reservas por usuário) pode ser contornada por requisições simultâneas do mesmo usuário. Isso deve ser considerado na Issue #5.
- A transição para `concluida` é manual, pela rota `POST /reservas/{id}/conclusao`. Não há rotina automática que conclua reservas após o fim.

## Implementação e evidências

**Issue relacionada:** [Issue #4 — Reservas e padrão State](https://github.com/MatheusCarriero/reservafacil-arquitetura/issues/4)

**Pull Request:** a ser vinculado após a abertura.

Arquivos principais:

- `app/domain/estados_reserva.py` — estados da reserva (State).
- `app/domain/modelos.py` — entidade `Reserva`, que delega as transições ao estado.
- `app/application/servico_reservas.py` — serviço de reservas.
- `app/infrastructure/repositorios/repositorio_reservas_sqlite.py` — persistência, `BEGIN IMMEDIATE` e atualização condicional.
- `app/api/reservas.py` — rotas HTTP de reservas.
- `tests/test_estados_reserva.py`, `tests/test_servico_reservas.py`, `tests/test_repositorio_reservas.py` e `tests/test_api_reservas.py` — testes automatizados.

Diagramas:

- [Sequência — criar e cancelar reserva](../diagrams/sequencia-reservas.md)
- [Classes — padrão State da reserva](../diagrams/classes-state-reserva.md)

Os links permanentes para as linhas de código serão adicionados após a revisão e a integração do Pull Request.
