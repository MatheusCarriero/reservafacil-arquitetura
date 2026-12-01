
# Matriz de Requisitos Acadêmicos — ReservaFácil

## 1. Objetivo

Este documento acompanha os requisitos da disciplina de Arquitetura de Software, relacionando cada exigência às atividades do ReservaFácil.

O objetivo é identificar o que já foi desenvolvido, o que ainda está pendente e quais evidências deverão ser apresentadas na entrega final.

## 2. Arquitetura e documentação

| Requisito | Responsável | Situação |
|---|---|---|
| Definição do estilo arquitetural | Integrante 1 | Integrado à main — PR #7 |
| Justificativa e alternativas descartadas | Integrante 1 | Integrado à main — ADR-0001 / PR #7 |
| Diagrama C4 — Contexto | Integrante 5 | Pendente |
| Diagrama C4 — Contêineres | Integrante 5 | Pendente |
| Diagrama C4 — Componentes | Integrante 1 | Versão inicial integrada à main — PR #7 |
| Diagrama de sequência | Integrante 3 | Implementado na branch `feat/reservas-state` — aguardando PR — [diagrams/sequencia-reservas.md](../diagrams/sequencia-reservas.md) |
| Descrição dos três atributos de qualidade prioritários | Grupo | Pendente |
| Trade-offs arquiteturais | Grupo | Parcialmente documentados |
| Documentação de implantação | Grupo | Pendente |

## 3. Decisões arquiteturais

| Documento | Tema planejado | Responsável | Situação |
|---|---|---|---|
| ADR-0001 | Arquitetura monolítica modular | Integrante 1 | Integrado à main — PR #7 |
| ADR-0002 | Persistência SQLite | Integrante 2 | Integrado à main — PR #13 |
| ADR-0003 | Serviço de reservas na camada Application e estados com State | Integrante 3 | Implementado na branch `feat/reservas-state` — aguardando PR — [ADR-0003](../adrs/0003-servico-reservas-e-state.md) |
| ADR-0004 | Implantação e operação | Integrante 5, com apoio do grupo | Pendente |
| ADR-0005 | Políticas de reserva | Integrante 4 | Pendente |

Os temas e responsáveis dos ADRs pendentes poderão ser ajustados pelo grupo, mantendo o mínimo de cinco decisões justificadas.

Cada ADR deverá apresentar contexto, decisão, alternativas, consequências positivas e negativas, status e evidências relacionadas ao código.

## 4. Princípios SOLID

| Princípio | Evidência esperada | Situação |
|---|---|---|
| SRP — Responsabilidade Única | Separação coerente das responsabilidades entre classes e serviços | Pendente de comprovação |
| OCP — Aberto/Fechado | Inclusão de novas políticas sem modificar o serviço principal | Pendente |
| LSP — Substituição de Liskov | Implementações intercambiáveis respeitando seus contratos | Pendente |
| ISP — Segregação de Interfaces | Interfaces específicas para responsabilidades distintas | Contratos criados; uso pendente |
| DIP — Inversão de Dependências | Serviços dependendo de abstrações em vez de repositórios concretos | Contratos criados; uso pendente |

**Responsabilidade:** o Integrante 4 coordena as evidências SOLID, com participação dos integrantes responsáveis pelo código.

A existência de interfaces não comprova, isoladamente, a aplicação completa dos princípios.

## 5. Padrões GoF

| Padrão | Responsável | Situação |
|---|---|---|
| State | Integrante 3 | Implementado na branch `feat/reservas-state` — aguardando PR — [diagrama de classes](../diagrams/classes-state-reserva.md) |
| Strategy | Integrante 4 | Pendente |
| Observer | Integrante 5 | Publicado nos PRs #9 a #12 — aguardando revisão e integração |

Para cada padrão serão necessários:

- Problema real que motivou sua utilização.
- Código funcional.
- Testes automatizados.
- Diagrama de classes.
- Justificativa dos benefícios e custos.
- Evidências com links permanentes do GitHub.

## 6. Qualidade e testes

| Requisito | Responsável | Situação |
|---|---|---|
| Configuração Ruff | Integrante 1 | Integrada à main — PR #1 |
| Configuração Pytest | Integrante 1 | Integrada à main — PR #1 |
| GitHub Actions | Integrante 1 | Integrado à main — PR #1 |
| Testes iniciais de domínio | Integrante 1 | Integrados à main — PR #7 |
| Testes dos repositórios SQLite | Integrante 2 | Implementados e integrados à main — PR #13 |
| Testes dos endpoints de cadastro | Integrante 2 | Implementados e integrados à main — PR #13 |
| Testes de reservas e conflitos | Integrante 3 | Implementado na branch `feat/reservas-state` — aguardando PR |
| Testes das políticas | Integrante 4 | Pendente |
| Testes de eventos | Integrante 5 | Aguardando revisão e integração dos PRs do Observer |
| Testes de integração | Integrante 1, com apoio do grupo | Plano integrado à main — PR #14; implementação parcial para cadastros e persistência |
| Evidências de Clean Code | Grupo | Pendente |
| Documentação ISO/IEC 25010:2023 | Grupo | Pendente |

O PR #13 incorporou 18 testes automatizados aprovados no GitHub Actions, contemplando persistência, cadastros, consultas, validações e isolamento do banco de dados.

## 7. Observabilidade

| Requisito | Responsável | Situação |
|---|---|---|
| Endpoint GET /health | Integrante 1 | Integrado à main — PR #1 |
| Health check detalhado | Integrante 5 | Publicado no PR #12 — aguardando integração |
| Logs estruturados | Integrante 5 | Publicados no PR #11 — aguardando integração |
| Justificativa do padrão transversal | Integrante 5 | Pendente |
| Testes dos mecanismos de observabilidade | Integrante 5 | Aguardando revisão e integração |

A existência do health check básico não significa que o conjunto completo de observabilidade esteja implementado.

## 8. GitHub e colaboração

| Requisito | Situação |
|---|---|
| Repositório compartilhado | Criado |
| GitHub Project | Criado |
| Issues distribuídas | Criadas |
| Branches por funcionalidade | Em utilização |
| Pull Requests | Em utilização |
| Revisão de código antes do merge | Realizada nos PRs #8 e #13 |
| Proteção efetiva da branch main | A verificar |
| Evidências da participação dos cinco integrantes | Em andamento |
| Estratégia de merge consistente | Em utilização, com revisão antes da integração |
| Links permanentes para evidências | Em atualização |

## 9. Evidências publicadas

**Estrutura inicial:**

- [PR #1 — Estrutura inicial](https://github.com/MatheusCarriero/reservafacil-arquitetura/pull/1)

**Arquitetura e contratos:**

- [PR #7 — Arquitetura e contratos](https://github.com/MatheusCarriero/reservafacil-arquitetura/pull/7)
- [ADR-0001 — Arquitetura monolítica modular](../adrs/0001-estrutura-geral.md)
- [Modelos de domínio](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/main/app/domain/modelos.py)
- [Contratos compartilhados](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/main/app/domain/contratos.py)

**Contexto acadêmico e matriz de requisitos:**

- [PR #8 — Contexto acadêmico e matriz de requisitos](https://github.com/MatheusCarriero/reservafacil-arquitetura/pull/8) — integrado à main.

**Persistência e cadastros:**

- [PR #13 — Persistência SQLite e cadastros](https://github.com/MatheusCarriero/reservafacil-arquitetura/pull/13) — integrado à main.
- [ADR-0002 — Persistência SQLite](../adrs/0002-persistencia-sqlite.md)
- [Testes de persistência](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/main/tests/test_persistencia.py)
- [Testes de API](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/main/tests/test_api_cadastros.py)

**Observer e observabilidade:**

- [PR #9 — Publicador de eventos](https://github.com/MatheusCarriero/reservafacil-arquitetura/pull/9) — aguardando integração.
- [PR #10 — Observadores de log e notificação](https://github.com/MatheusCarriero/reservafacil-arquitetura/pull/10) — aguardando integração.
- [PR #11 — Logs estruturados](https://github.com/MatheusCarriero/reservafacil-arquitetura/pull/11) — aguardando integração.
- [PR #12 — Health check detalhado](https://github.com/MatheusCarriero/reservafacil-arquitetura/pull/12) — aguardando integração.

**Planejamento de testes:**

- [PR #14 — Plano de testes de integração](https://github.com/MatheusCarriero/reservafacil-arquitetura/pull/14) — integrado à main.

## 10. Critérios para marcar um requisito como concluído

Um requisito só deverá ser marcado como concluído quando:

1. A implementação necessária estiver pronta.
2. Os testes correspondentes estiverem aprovados.
3. A documentação estiver atualizada.
4. As evidências utilizarem links permanentes para as linhas relevantes.
5. O Pull Request tiver sido revisado e integrado à branch principal.

A matriz deverá ser atualizada conforme o desenvolvimento do projeto avançar.