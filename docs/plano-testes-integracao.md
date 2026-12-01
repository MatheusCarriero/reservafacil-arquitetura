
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
| TI-03 | Criar reserva com usuário e sala existentes | Reserva registrada | Integrantes 2 e 3 | Implementado na branch `feat/reservas-state` — aguardando PR |
| TI-04 | Tentar reservar uma sala inexistente | Operação rejeitada | Integrante 3 | Implementado na branch `feat/reservas-state` — aguardando PR |
| TI-05 | Criar reservas com horários sobrepostos na mesma sala | Conflito detectado e segunda reserva rejeitada | Integrantes 2 e 3 | Implementado na branch `feat/reservas-state` — aguardando PR |
| TI-06 | Criar reservas simultâneas para o mesmo horário | Não permitir duas reservas conflitantes persistidas | Integrantes 2 e 3 | Implementado na branch `feat/reservas-state` — aguardando PR |
| TI-07 | Criar reservas válidas em salas diferentes | Ambas registradas | Integrante 3 | Implementado na branch `feat/reservas-state` — aguardando PR |
| TI-08 | Solicitar reserva com horário inicial posterior ou igual ao final | Solicitação rejeitada | Integrante 3 | Implementado na branch `feat/reservas-state` — aguardando PR |
| TI-09 | Cancelar uma reserva válida | Estado e persistência atualizados conforme a regra definida | Integrante 3 | Implementado na branch `feat/reservas-state` — aguardando PR |
| TI-10 | Aplicar política que rejeita uma reserva | Reserva não persistida | Integrante 4 | Pendente |
| TI-11 | Substituir a estratégia de validação | Serviço utiliza a política selecionada | Integrante 4 | Pendente |
| TI-12 | Criar reserva e publicar evento | Observadores registrados recebem o evento esperado | Integrantes 3 e 5 | Implementado na branch `feat/reservas-state` — aguardando PR |
| TI-13 | Cancelar reserva e publicar evento | Observadores recebem o evento de cancelamento | Integrantes 3 e 5 | Implementado na branch `feat/reservas-state` — aguardando PR |
| TI-14 | Executar GET /health | API responde com o status esperado | Integrantes 1 e 5 | Básico implementado; versão detalhada pendente |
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

Os testes existentes não representam a conclusão de todos os cenários deste planejamento. A implementação de reservas, conflitos, Strategy, State e integração dos eventos continua pendente.

## 6. Cenários críticos pendentes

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

**Observação:** o contrato `criar_se_disponivel` já está definido, mas a garantia de atomicidade ainda precisa ser implementada e validada.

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

O momento de publicação e o tratamento de falhas dos observadores deverão ser definidos durante a integração.

## 7. Decisões pendentes antes da implementação

A equipe deverá confirmar:

1. Como serão representados e validados os fusos horários.
2. Se reservas consecutivas, sem sobreposição real, serão permitidas.
3. Quais transições de estado serão aceitas.
4. Como o cancelamento afetará a disponibilidade.
5. Quais códigos HTTP serão utilizados em cada erro.
6. Como serão tratadas transações e solicitações concorrentes no SQLite.
7. Se falhas nos observadores deverão afetar ou não a operação principal.

Essas decisões devem ser alinhadas aos integrantes responsáveis e documentadas quando necessário.

**Atualização — Issue #4:** os itens 1 a 7 foram propostos no [ADR-0003](../adrs/0003-servico-reservas-e-state.md): horários com fuso obrigatório e gravados em UTC; reservas consecutivas permitidas; transições definidas pelo padrão State; reservas canceladas liberam o horário; códigos HTTP 404, 409 e 422; criação protegida por `BEGIN IMMEDIATE`; falhas de observadores isoladas pelo publicador, sem afetar a operação principal.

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

**Status: Planejamento documentado; implementação parcial dos testes de API e persistência.**

### Estrutura, arquitetura e documentação

- PR #1 — Estrutura inicial: integrado à main.
- PR #7 — Arquitetura e contratos: integrado à main.
- PR #8 — Contexto acadêmico e matriz de requisitos: integrado à main.
- PR #13 — Persistência SQLite e cadastros: integrado à main.
- PR #14 — Plano de testes de integração: integrado à main.

### Desenvolvimento dos módulos

- Integrante 2 — SQLite e cadastros: implementação integrada à main.
- Integrante 3 — Reservas e State: aguardando desenvolvimento e integração.
- Integrante 4 — Strategy e SOLID: aguardando desenvolvimento e integração.
- Integrante 5 — Observer e observabilidade: PRs #9, #10, #11 e #12 publicados, aguardando revisão e integração.

### Próximas atividades

As prioridades serão:

- Revisar e integrar os PRs de Observer e observabilidade.
- Implementar os cenários de criação e cancelamento de reservas.
- Validar conflitos de horários e concorrência.
- Implementar e testar as políticas Strategy.
- Validar as transições de estado das reservas.
- Integrar e testar a publicação dos eventos Observer.
- Ampliar os testes dos endpoints e mecanismos de observabilidade.

As funcionalidades ainda não integradas à main não serão consideradas concluídas.

O plano será atualizado conforme os Pull Requests forem revisados e integrados.