
# Plano de Testes de Integração — ReservaFácil

## 1. Objetivo

Este documento estabelece os cenários de testes de integração do ReservaFácil.

O objetivo é verificar se os módulos de usuários, salas, reservas, políticas, persistência e eventos funcionam corretamente quando conectados.

O planejamento foi elaborado de forma incremental, considerando as funcionalidades já integradas à aplicação e aquelas que ainda dependem do desenvolvimento dos integrantes.

Os cenários possuem classificação de situação para distinguir testes implementados, parcialmente cobertos e pendentes.

## 2. Escopo

Os testes deverão avaliar:

- Comunicação entre a API e os serviços de aplicação.
- Integração dos serviços com os repositórios SQLite.
- Persistência e recuperação das informações.
- Regras de criação e cancelamento de reservas.
- Verificação de conflitos de horários.
- Aplicação de políticas de negócio.
- Controle de estados das reservas.
- Publicação e tratamento de eventos.
- Tratamento de erros.
- Isolamento dos bancos utilizados nos testes.

## 3. Estratégia de testes

Os testes de integração serão implementados utilizando Pytest, com um banco SQLite temporário e isolado para cada teste ou conjunto de testes.

Sempre que possível, serão utilizados os componentes reais da aplicação.

Simulações serão utilizadas apenas para isolar dependências externas ou funcionalidades que não façam parte do cenário avaliado.

Os testes não deverão depender de dados cadastrados manualmente ou da ordem de execução de outros testes.

Os testes existentes de persistência e API serão aproveitados, evitando duplicidade de cenários já cobertos.

## 4. Matriz de cenários

| ID | Cenário | Resultado esperado | Responsável | Situação |
|---|---|---|---|---|
| TI-01 | Cadastrar usuário válido | Usuário persistido e recuperável | Integrante 2 | Implementado — PR #13 |
| TI-02 | Cadastrar sala válida | Sala persistida e recuperável | Integrante 2 | Implementado — PR #13 |
| TI-03 | Criar reserva com usuário e sala existentes | Reserva registrada | Integrantes 2 e 3 | Implementado — PR #19 |
| TI-04 | Tentar reservar uma sala inexistente | Operação rejeitada | Integrante 3 | Implementado — PR #19 |
| TI-05 | Criar reservas com horários sobrepostos na mesma sala | Conflito detectado e segunda reserva rejeitada | Integrantes 2 e 3 | Implementado — PRs #18 e #19 |
| TI-06 | Criar reservas simultâneas para o mesmo horário | Não permitir duas reservas conflitantes persistidas | Integrantes 2 e 3 | Implementado — PR #18 (teste com 8 threads) |
| TI-07 | Criar reservas válidas em salas diferentes | Ambas registradas | Integrante 3 | Implementado — PR #18 |
| TI-08 | Solicitar reserva com horário inicial posterior ou igual ao final | Solicitação rejeitada | Integrante 3 | Implementado — PR #19 |
| TI-09 | Cancelar uma reserva válida | Estado e persistência atualizados conforme a regra definida | Integrante 3 | Implementado — PR #19 |
| TI-10 | Aplicar política que rejeita uma reserva | Reserva não persistida | Integrante 4 | Implementado — PR #29 |
| TI-11 | Substituir a estratégia de validação | Serviço utiliza a política selecionada | Integrante 4 | Implementado — PR #29 |
| TI-12 | Criar reserva e publicar evento | Observadores registrados recebem o evento esperado | Integrantes 3 e 5 | Implementado e testado — PR #19 |
| TI-13 | Cancelar reserva e publicar evento | Observadores recebem o evento de cancelamento | Integrantes 3 e 5 | Implementado e testado — PR #19 |
| TI-14 | Executar GET /health | API responde com o status esperado | Integrantes 1 e 5 | Implementado — PR #1; rota detalhada no PR #12 |
| TI-15 | Recuperar registros após encerramento da conexão de escrita | Registros permanecem disponíveis em nova conexão SQLite | Integrante 2 | Coberto pelos testes de persistência do PR #13 |

## 5. Testes automatizados já implementados

O PR #13 incorporou testes automatizados de persistência e API, com 18 testes aprovados no GitHub Actions.

Entre os cenários já cobertos estão:

### 5.1. Usuários

- Criação e recuperação de usuários.
- Listagem de usuários.
- Normalização de nome e e-mail.
- Rejeição de e-mails duplicados.
- Retorno HTTP 409 para e-mail já cadastrado.

### 5.2. Salas

- Criação e recuperação de salas.
- Listagem de salas.
- Validação de capacidade.
- Consulta de salas ativas.

### 5.3. Persistência e isolamento

- Fechamento das conexões SQLite após utilização.
- Desfazimento de transações em caso de erro.
- Utilização de banco temporário nos testes de API.
- Recuperação de registros utilizando novas conexões.

### 5.4. API

- Cadastro e consulta de usuários.
- Cadastro e consulta de salas.
- Verificação do endpoint GET /health.
- Verificação do isolamento do banco utilizado nos testes.

**Evidência:** [PR #13 — Persistência SQLite e cadastros](https://github.com/MatheusCarriero/reservafacil-arquitetura/pull/13).

Os cenários de cadastros, reservas, conflitos, State e eventos foram implementados nos PRs #13 e #17 a #19. As políticas concretas Strategy e os respectivos testes foram implementados nos PRs #23 e #29 (Issue #5).

### 5.5. Reservas, concorrência e eventos

- PR #17: transições entre os estados ativa, cancelada e concluída.
- PR #18: persistência, fusos horários, conflitos e concorrência no SQLite.
- PR #19: criação, consulta, disponibilidade, cancelamento e conclusão pela API.
- PR #19: testes de publicação dos eventos de criação e cancelamento.
- PRs #9 a #12: observadores, logs JSON e verificações de saúde.

## 6. Cenários críticos: cobertos e pendentes

### 6.1. Conflito entre reservas

**Objetivo:** garantir que uma sala não seja reservada duas vezes para períodos sobrepostos.

**Preparação:**

- Criar um usuário.
- Criar uma sala.
- Registrar uma reserva válida.

**Execução:**

- Tentar criar outra reserva para a mesma sala em horário sobreposto.

**Resultado esperado:**

- A segunda solicitação é rejeitada.
- Apenas a reserva original permanece registrada.

### 6.2. Concorrência na criação de reservas

**Objetivo:** verificar o comportamento quando duas solicitações tentam reservar a mesma sala simultaneamente.

**Preparação:**

- Criar uma sala disponível.
- Preparar duas solicitações com horários conflitantes.

**Execução:**

- Disparar as solicitações concorrentes.

**Resultado esperado:**

- Não existem duas reservas conflitantes persistidas após a execução.

**Evidência:** o PR #18 implementou a criação atômica com `BEGIN IMMEDIATE` e testou oito solicitações simultâneas para a mesma sala e horário.

### 6.3. Integração com políticas de reserva

**Objetivo:** verificar se as políticas de negócio são respeitadas pelo serviço de reservas.

**Execução:**

- Configurar uma política que rejeite determinada solicitação.
- Tentar registrar uma reserva que viole essa política.

**Resultado esperado:**

- A validação impede a criação da reserva.
- Nenhuma reserva inválida é persistida.

### 6.4. Integração com eventos

**Objetivo:** verificar a publicação de eventos quando uma reserva é criada.

**Execução:**

- Registrar um observador.
- Criar uma reserva válida.
- Verificar o evento recebido.

**Resultado esperado:**

- O evento corresponde à reserva efetivamente criada.
- Os identificadores e o tipo do evento estão corretos.

A publicação ocorre após a persistência, conforme o PR #19. O publicador isola falhas de observadores, conforme o PR #9.

## 7. Decisões adotadas e riscos remanescentes

As decisões de fusos horários, períodos consecutivos, transições State, cancelamento, códigos HTTP e controle de concorrência estão documentadas no [ADR-0003](../adrs/0003-servico-reservas-e-state.md) e implementadas nos PRs #17 a #19.

- Horários devem ter fuso e são normalizados para UTC.
- Reservas consecutivas são permitidas; reservas sobrepostas, bloqueadas.
- Reservas canceladas liberam o horário.
- Mudanças de estado são controladas pelo padrão State.
- A criação usa `BEGIN IMMEDIATE` para proteger contra gravações simultâneas conflitantes.
- Os eventos de criação e cancelamento são publicados após a persistência, com falhas isoladas por observador.

**Risco tratado:** políticas que dependem de contagem, como o limite de reservas por usuário, passaram a ser avaliadas dentro da transação de criação, sob o mesmo `BEGIN IMMEDIATE`. O teste com 8 pedidos simultâneos do mesmo usuário confirma que apenas uma reserva é gravada com limite 1 ([ADR-0005](../adrs/0005-politicas-reserva-strategy.md)).

## 8. Critérios de conclusão

Os testes de integração serão considerados concluídos quando:

- Os cenários aplicáveis estiverem automatizados.
- Os testes executarem em um banco isolado.
- Não houver dependência da ordem de execução.
- Os casos críticos de conflito forem aprovados.
- O Pytest e o Ruff estiverem aprovados.
- O Pull Request correspondente tiver sido revisado e integrado.
- As evidências estiverem documentadas com links permanentes para o código.

## 9. Responsabilidades

O **Integrante 1** coordenará o planejamento e a execução dos testes de integração.

Os integrantes responsáveis pelos módulos deverão apoiar a preparação dos cenários e corrigir falhas encontradas em seus componentes.

O planejamento dos testes não substitui os testes unitários que cada integrante deverá implementar.

## 10. Situação atual

**Atualização: 30/11/2026.**

**Status:** estrutura, SQLite, cadastros, State, Strategy, reservas e Observer integrados à `main` até o PR #29. Esta finalização complementa as evidências de integração das notificações internas na API.

- Estrutura e arquitetura: PRs #1 e #7 integrados.
- Persistência e cadastros: PR #13 integrado.
- Reservas e State: PRs #17, #18 e #19 integrados.
- Observer, logs JSON e health check detalhado: PRs #9 a #12 integrados.
- Documentação do State: PR #20 em revisão.
- Documentação transversal e C4 de contexto/contêineres: PR #16 em revisão.
- Strategy: PRs #23 e #29, com ADR-0005 e diagrama no PR #26 (Issue #5).

O GitHub Actions do PR #19 aprovou 100 testes, Ruff Check e Ruff Format. O plano deve ser atualizado após a integração das políticas Strategy e dos testes finais.
