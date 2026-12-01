# Atributos de qualidade prioritários — ReservaFácil

## 1. Objetivo e referência

Este documento identifica três atributos de qualidade prioritários para o ReservaFácil, explica sua importância no cenário de reservas de salas e relaciona decisões arquiteturais, mecanismos implementados, evidências e limitações.

A referência é a **ISO/IEC 25010:2023 — Product quality model**, cujo modelo de qualidade de produto apresenta nove características. Para este projeto, foram priorizadas **manutenibilidade, confiabilidade e eficiência de desempenho**. A **testabilidade** é tratada dentro da manutenibilidade, e não como uma quarta característica independente.

Referência oficial: [ISO/IEC 25010:2023 — ISO](https://www.iso.org/standard/78176.html).

A seleção representa uma **priorização acadêmica**, e não uma certificação de conformidade com a norma. A análise considera a arquitetura integrada, incluindo State, Strategy e Observer; o desempenho continua sem mensuração quantitativa.

## 2. Características selecionadas

| Característica | Por que é prioritária | Decisões relacionadas | Situação da evidência |
|---|---|---|---|
| **Manutenibilidade** | Cinco integrantes trabalham em módulos diferentes; o sistema deve permitir alterações localizadas e testes isolados. | ADR-0001; separação em camadas; contratos de domínio; Ruff; Pytest; GitHub Actions. | Evidências de organização e testes disponíveis; mensuração de esforço de manutenção não realizada. |
| **Confiabilidade** | Reservas conflitantes, transições indevidas e erros de persistência afetam diretamente a consistência dos registros. | ADR-0002; ADR-0003; State; transações SQLite; controle de concorrência; tratamento de erros. | Testes de conflitos, estados e concorrência disponíveis; disponibilidade operacional contínua não medida. |
| **Eficiência de desempenho** | A consulta e o registro de reservas devem funcionar com custo operacional compatível com a proposta de monolito modular. | ADR-0001; ADR-0002; SQLite local; operação síncrona do Observer; `BEGIN IMMEDIATE`. | Escolhas e limitações identificadas; ainda **não existem benchmarks** que comprovem latência, throughput ou consumo de recursos. |

## 3. Manutenibilidade

### 3.1 Problema e objetivo

O desenvolvimento colaborativo exige clareza sobre onde ficam as regras de negócio, as rotas HTTP e os detalhes de banco de dados. A prioridade é permitir a evolução de um módulo com impacto previsível sobre os demais.

### 3.2 Soluções arquiteturais utilizadas

- O monolito modular separa `app/api/`, `app/application/`, `app/domain/` e `app/infrastructure/`.
- `ServicoReservas` coordena casos de uso utilizando contratos de repositórios e publicação de eventos, em vez de depender diretamente do SQLite ou de classes de observadores concretas.
- O domínio modela transições de reserva com **State**, evitando espalhar regras de mudança de status pela API.
- Ruff e Pytest são executados automaticamente no GitHub Actions.
- Os testes usam dependências substituíveis, relógio controlado e bancos SQLite temporários.

### 3.3 Testabilidade como subcaracterística

A testabilidade é uma parte importante da manutenibilidade neste projeto. Ela aparece na possibilidade de verificar o serviço de reservas separadamente da API, substituir o relógio durante os testes e exercitar repositórios com bancos isolados.

O último workflow da `main` consultado após o PR #21 registrou **100 testes aprovados, Ruff Check aprovado e Ruff Format aprovado**. Esse resultado demonstra o estado da suíte automatizada naquela execução, mas não equivale a uma medida de cobertura de código ou garantia de ausência de defeitos.

### 3.4 Evidências verificáveis

- [Arquitetura e contratos — ADR-0001](../adrs/0001-estrutura-geral.md).
- [Contratos `Protocol` de repositórios, políticas e eventos](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/4a7bd09edf1efb1d018decf96178da494130d88f/app/domain/contratos.py#L15-L80).
- [Serviço de reservas com dependências injetadas](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/4a7bd09edf1efb1d018decf96178da494130d88f/app/application/servico_reservas.py#L36-L57).
- [Testes do serviço com relógio controlado](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/4a7bd09edf1efb1d018decf96178da494130d88f/tests/test_servico_reservas.py#L36-L62).
- [GitHub Actions — execução após o PR #21](https://github.com/MatheusCarriero/reservafacil-arquitetura/actions/runs/46560302284).

### 3.5 Critérios de avaliação

| Indicador | Forma de verificar | Situação |
|---|---|---|
| Testes automatizados sem falhas | Execução de `python -m pytest -q` no CI | Atendido na execução de referência: 100 testes aprovados. |
| Lint e formatação aprovados | `python -m ruff check .` e `python -m ruff format --check .` | Atendido na execução de referência. |
| Alterações localizadas por módulo | Revisão dos arquivos modificados nos PRs e de suas dependências | Evidências qualitativas disponíveis; sem métrica histórica de esforço. |
| Testes de regras sem depender de serviço externo | Testes do domínio e do serviço com doubles de dependência e SQLite temporário | Demonstrado nos testes existentes. |

**Limitação:** ainda faltam as políticas concretas Strategy e a demonstração consolidada dos cinco princípios SOLID. A aprovação do Ruff não comprova automaticamente esses princípios.

## 4. Confiabilidade

### 4.1 Problema e objetivo

Para o ReservaFácil, a principal falha a evitar é confirmar reservas incompatíveis para a mesma sala e intervalo. Também é importante preservar transições de estado válidas, tratar dados incorretos e registrar eventos sem comprometer uma operação persistida.

### 4.2 Soluções arquiteturais utilizadas

- Datas de reserva precisam informar fuso horário e são normalizadas para UTC.
- O repositório impede sobreposição de reservas ativas para a mesma sala e permite horários consecutivos sem sobreposição.
- A criação de reservas usa `BEGIN IMMEDIATE`, reunindo verificação de conflito e inserção na mesma transação SQLite.
- A atualização de status verifica também o status anterior, impedindo que uma alteração concorrente seja aceita silenciosamente.
- O padrão State restringe os cancelamentos e as conclusões aos momentos permitidos.
- O publicador Observer isola falhas de observadores, registrando erros sem interromper a notificação dos demais.

### 4.3 Evidências verificáveis

- [Criação atômica no repositório SQLite](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/4a7bd09edf1efb1d018decf96178da494130d88f/app/infrastructure/repositorios/repositorio_reservas_sqlite.py#L41-L69).
- [Teste de oito solicitações simultâneas](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/4a7bd09edf1efb1d018decf96178da494130d88f/tests/test_repositorio_reservas.py#L147-L178).
- [Testes de sobreposição, períodos consecutivos e diferentes fusos](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/4a7bd09edf1efb1d018decf96178da494130d88f/tests/test_repositorio_reservas.py#L87-L136).
- [Implementação de State](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/4a7bd09edf1efb1d018decf96178da494130d88f/app/domain/estados_reserva.py#L44-L77).
- [Teste HTTP: conflito retorna 409](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/4a7bd09edf1efb1d018decf96178da494130d88f/tests/test_api_reservas.py#L83-L97).
- [Isolamento de falhas no publicador de eventos](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/4a7bd09edf1efb1d018decf96178da494130d88f/app/infrastructure/publicador_eventos.py#L16-L27).

### 4.4 Critérios de avaliação

| Indicador | Forma de verificar | Situação |
|---|---|---|
| Nenhuma reserva conflitante persistida no cenário de concorrência testado | Teste com oito threads solicitando a mesma sala/período | Atendido no teste automatizado. |
| Bloqueio de transições de estado inválidas | Testes de cancelamento e conclusão | Coberto pela suíte automatizada. |
| Resposta HTTP coerente em conflitos e erros de validação | Testes da API de reservas | Coberto por testes com 404, 409 e 422, conforme o caso. |
| Disponibilidade e recuperação após falha do processo | Testes de longa duração e recuperação | **Não avaliadas**. |

**Limitação:** o SQLite é adequado ao escopo local e acadêmico, mas a confiabilidade observada nos testes não deve ser confundida com disponibilidade de produção, backup, tolerância a falhas de hardware ou recuperação após interrupções.

## 5. Eficiência de desempenho

### 5.1 Problema e objetivo

O sistema precisa consultar disponibilidade e registrar reservas sem introduzir infraestrutura desproporcional. A opção por FastAPI, SQLite e um monolito modular atende à simplicidade de operação pretendida, mas **não demonstra por si só** tempos de resposta ou capacidade de atendimento sob carga.

### 5.2 Decisões e trade-offs

- **Monolito e SQLite local:** menos componentes para iniciar e integrar, mas limitações para múltiplas instâncias e cargas de escrita elevadas.
- **Transação com `BEGIN IMMEDIATE`:** prioriza consistência das reservas, mas serializa gravações concorrentes, podendo elevar latência ou produzir erro de bloqueio sob maior disputa.
- **Observer síncrono em memória:** reduz a complexidade operacional e não requer mensageria externa, mas a duração de cada observador influencia o tempo da requisição.
- **Sem medições de produção:** o tempo informado na execução dos testes automatizados mede a suíte no ambiente de CI, **não** a latência da API nem o throughput do sistema.

### 5.3 Evidências verificáveis

- [ADR-0001 — escolha do monolito modular](../adrs/0001-estrutura-geral.md).
- [ADR-0002 — escolha do SQLite](../adrs/0002-persistencia-sqlite.md).
- [ADR-0003 — custos da transação de escrita e concorrência](../adrs/0003-servico-reservas-e-state.md).
- [ADR-0004 — custo da publicação síncrona](../adrs/0004-observer-e-observabilidade.md).
- [Transação com bloqueio antes de verificar conflitos](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/4a7bd09edf1efb1d018decf96178da494130d88f/app/infrastructure/repositorios/repositorio_reservas_sqlite.py#L41-L69).

### 5.4 Proposta de avaliação ainda não executada

| Indicador proposto | Procedimento | Estado |
|---|---|---|
| Tempo de resposta de consulta de disponibilidade | Medir mediana e percentil 95 de `GET /reservas/disponibilidade` em ambiente controlado | Não medido. |
| Tempo de criação de reserva | Medir mediana e percentil 95 de `POST /reservas` com dados válidos | Não medido. |
| Comportamento sob concorrência | Repetir cargas de escrita em níveis crescentes, registrando latência, recusas por conflito e falhas de bloqueio | Correção funcional testada; desempenho ainda não medido. |
| Utilização de recursos | Observar uso de CPU, memória e tamanho do arquivo SQLite durante os ensaios | Não medido. |

Os testes de desempenho precisam registrar ambiente, volume de dados, número de solicitações e concorrência para que os resultados sejam interpretáveis. **Nenhum valor de latência, throughput ou uso de recursos é afirmado como resultado do projeto nesta etapa.**

## 6. Síntese dos trade-offs arquiteturais

| Escolha | Benefício priorizado | Custo ou limitação aceita |
|---|---|---|
| Monolito modular em camadas | Manutenção e testes mais simples para a equipe de cinco integrantes | Mais abstrações e necessidade de coordenação entre módulos. |
| SQLite com `BEGIN IMMEDIATE` | Consistência na criação de reservas concorrentes | Escritas serializadas e possível espera por bloqueio. |
| State | Centralização das transições e bloqueio de operações inválidas | Mais classes e indireção. |
| Observer síncrono em memória | Baixo acoplamento e operação sem infraestrutura externa | Eventos não duráveis e atraso potencial por observadores lentos. |
| Pytest, Ruff e CI por Pull Request | Regressões e problemas estáticos detectados antes do merge | A suíte não substitui testes de carga, segurança, recuperação nem avaliação manual. |

## 7. Pendências para a entrega final

- Strategy e SOLID já foram integrados e documentados; o Observer de notificações internas também foi conectado ao fluxo da API, com [teste de integração](../tests/test_integracao_notificacoes.py).
- Definir se serão realizados ensaios básicos de desempenho; até lá, manter o atributo como **prioritário, mas não medido**.
- Verificar se a matriz de requisitos, o README e os demais documentos estão coerentes com a situação final das Issues e dos PRs.
- Não apresentar testes funcionais como certificação de conformidade ISO/IEC 25010:2023.

## 8. Referências

- [ISO/IEC 25010:2023 — Product quality model (página oficial)](https://www.iso.org/standard/78176.html).
- [Matriz de requisitos acadêmicos](matriz-requisitos.md).
- [Plano de testes de integração](plano-testes-integracao.md).
- [ADR-0001 a ADR-0004](../adrs/0001-estrutura-geral.md).
