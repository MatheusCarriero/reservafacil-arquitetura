# ADR-0002 — Persistência relacional com SQLite

## Status

Aceito para implementação — associado à Issue #2. A integração deverá ser revisada no Pull Request desta entrega.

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

- Esquema e conexões: `app/infrastructure/database.py`.
- Repositório de usuários: `app/infrastructure/repositorios/repositorio_usuarios_sqlite.py`.
- Repositório de salas: `app/infrastructure/repositorios/repositorio_salas_sqlite.py`.
- Contratos: `app/domain/contratos.py`.
- Testes: `tests/test_persistencia.py` e `tests/test_api_cadastros.py`.

O link permanente com hash do commit e o número do Pull Request devem ser preenchidos após o commit desta implementação.
