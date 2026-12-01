# ADR-0002 — Persistência relacional com SQLite

## Status

Aceito para implementação — associado à Issue #3. A integração deverá ser revisada no Pull Request desta entrega.

## Contexto

O ReservaFácil precisa armazenar usuários, salas e reservas de forma persistente. O sistema é um monólito modular acadêmico, com execução local e sem necessidade atual de um servidor de banco de dados independente.

A persistência precisa garantir identificadores, unicidade de e-mail, relacionamentos entre reservas, usuários e salas, além de permitir testes automatizados isolados.

## Decisão

Adotar SQLite por meio do módulo padrão `sqlite3` do Python, mantendo o acesso ao banco na camada `app/infrastructure/`.

As tabelas `usuarios`, `salas` e `reservas` são criadas pelo esquema versionado em `app/infrastructure/database.py`. As chaves estrangeiras são habilitadas em cada conexão. Os repositórios concretos implementam os contratos definidos em `app/domain/contratos.py`.

## Alternativas consideradas

### PostgreSQL

Não adotado nesta etapa porque exigiria um serviço externo para desenvolvimento e testes, aumentando o custo operacional sem necessidade demonstrada pelo escopo atual.

### ORM

Não adotado nesta etapa porque o grupo definiu o uso de SQLite com `sqlite3` e quer manter explícito o SQL e o mecanismo de persistência.

### Arquivos JSON

Descartados porque não oferecem, por si só, as garantias relacionais e restrições de integridade necessárias para associar reservas a usuários e salas.

## Consequências positivas

- Banco embarcado e simples de executar localmente.
- Nenhum servidor externo para instalar.
- Transações e restrições relacionais disponíveis.
- Testes podem usar bancos temporários.
- SQL explícito facilita compreender as consultas realizadas.

## Consequências negativas

- Menor adequação a cenários de alta concorrência de escrita.
- Escalabilidade e operação distribuída mais limitadas que um servidor de banco dedicado.
- Consultas SQL ficam vinculadas ao dialeto SQLite.
- Evoluções do esquema exigirão estratégia de migração.

## Evidências de implementação

- [Issue #3 — Persistência e cadastros](https://github.com/MatheusCarriero/reservafacil-arquitetura/issues/3)
- [Pull Request #13](https://github.com/MatheusCarriero/reservafacil-arquitetura/pull/13)
- [Commit inicial da implementação](https://github.com/MatheusCarriero/reservafacil-arquitetura/commit/a4161e9)
- [Commit das correções solicitadas na revisão](https://github.com/MatheusCarriero/reservafacil-arquitetura/commit/4035bed)
- [Versão validada após integração com a main](https://github.com/MatheusCarriero/reservafacil-arquitetura/commit/e6a5c677b3d1c5908811f41bbc78917054fca7cf)
- [Esquema e gerenciamento de conexões SQLite](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/e6a5c677b3d1c5908811f41bbc78917054fca7cf/app/infrastructure/database.py)
- [Repositório de usuários](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/e6a5c677b3d1c5908811f41bbc78917054fca7cf/app/infrastructure/repositorios/repositorio_usuarios_sqlite.py)
- [Repositório de salas](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/e6a5c677b3d1c5908811f41bbc78917054fca7cf/app/infrastructure/repositorios/repositorio_salas_sqlite.py)
- [Contratos do domínio](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/e6a5c677b3d1c5908811f41bbc78917054fca7cf/app/domain/contratos.py)
- [Configuração de isolamento dos testes](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/e6a5c677b3d1c5908811f41bbc78917054fca7cf/tests/conftest.py)
- [Testes de persistência](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/e6a5c677b3d1c5908811f41bbc78917054fca7cf/tests/test_persistencia.py)
- [Testes da API de cadastros](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/e6a5c677b3d1c5908811f41bbc78917054fca7cf/tests/test_api_cadastros.py)
- [Refatoração da exceção de e-mail duplicado](https://github.com/MatheusCarriero/reservafacil-arquitetura/commit/f63f3497a9b9c32150bd297323f64c4e298b7fd7)
- [Exceções do domínio](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/f63f3497a9b9c32150bd297323f64c4e298b7fd7/app/domain/excecoes.py)
- [API de usuários refatorada](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/f63f3497a9b9c32150bd297323f64c4e298b7fd7/app/api/usuarios.py)

## Validação após revisão


- Fechamento explícito das conexões SQLite.
- Commit e rollback das transações.
- Isolamento do banco de dados durante os testes.
- Testes automatizados de fechamento, rollback e isolamento.
- Branch atualizada com a main.
- Exceção EmailJaCadastradoError centralizada no domínio.
- Remoção da dependência direta da API em relação à exceção da infraestrutura.
- Melhoria do desacoplamento entre camadas, respeitando o DIP.
- Pytest: 18 testes aprovados, nenhuma falha e um aviso de depreciação.
- Ruff: nenhuma violação encontrada.
- Formatação: 31 arquivos validados.