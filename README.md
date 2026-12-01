# ReservaFácil

API acadêmica para gerenciamento de reservas de salas, desenvolvida como trabalho final da disciplina de **Arquitetura de Software**.

O projeto permite cadastrar usuários e salas, criar e consultar reservas, verificar a disponibilidade de horários e controlar o cancelamento e a conclusão das reservas, com persistência em SQLite.

## Objetivo

Centralizar o gerenciamento de salas e impedir reservas conflitantes, demonstrando decisões arquiteturais justificadas, separação de responsabilidades, testes automatizados e aplicação de padrões de projeto em um problema real.

## Tecnologias

- **Python 3.13** — linguagem principal.
- **FastAPI e Pydantic** — API HTTP e validação dos dados de entrada.
- **SQLite (`sqlite3`)** — persistência local.
- **Pytest** — testes automatizados.
- **Ruff** — lint e formatação.
- **GitHub Actions** — integração contínua.
- **Mermaid** — diagramas de arquitetura e comportamento.

## Arquitetura

O ReservaFácil segue uma arquitetura de **monolito modular em camadas**, organizada em:

| Camada | Diretório | Responsabilidade |
|---|---|---|
| API | `app/api/` | Endpoints HTTP, validação e respostas |
| Application | `app/application/` | Coordenação dos casos de uso de reservas |
| Domain | `app/domain/` | Entidades, regras, estados, eventos e contratos |
| Infrastructure | `app/infrastructure/` | SQLite, repositórios, publicador de eventos e logging |

A decisão e suas alternativas estão documentadas no [ADR-0001](adrs/0001-estrutura-geral.md).

### Padrões de projeto

- **State — implementado:** controla transições entre os estados `ativa`, `cancelada` e `concluida` de uma reserva. Consulte o [ADR-0003](adrs/0003-servico-reservas-e-state.md) e o [diagrama de classes](diagrams/classes-state-reserva.md).
- **Observer — implementado:** publica eventos de criação e cancelamento de reservas para observadores registrados. O fluxo principal registra o observador de log e o observador de notificações internas, verificados por teste de integração da API. As mensagens permanecem somente em memória. Consulte o [ADR-0004](adrs/0004-observer-e-observabilidade.md).
- **Strategy — implementado:** políticas de reserva intercambiáveis (duração máxima de 4 horas, até 3 reservas ativas por usuário e antecedência máxima de 90 dias), aplicadas pelo serviço de reservas dentro da transação de criação. Consulte o [ADR-0005](adrs/0005-politicas-reserva-strategy.md) e o [diagrama de classes](diagrams/classes-strategy-politicas.md).

## Requisitos e instalação

É necessário ter **Python 3.13** e **Git** instalados.

```powershell
git clone https://github.com/MatheusCarriero/reservafacil-arquitetura.git
cd reservafacil-arquitetura
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Os comandos de ativação acima são para **Windows PowerShell**.

## Execução

Com o ambiente virtual ativado:

```powershell
python -m uvicorn app.main:app --reload
```

Endereços locais:

- **Documentação interativa (Swagger):** http://127.0.0.1:8000/docs
- **Health check básico:** http://127.0.0.1:8000/health
- **Health check detalhado:** http://127.0.0.1:8000/health/detalhes

O banco SQLite é inicializado automaticamente. Por padrão, é utilizado `data/reservafacil.db`. O caminho pode ser alterado por meio da variável de ambiente `RESERVAFACIL_DATABASE`.

## Endpoints principais

| Método | Rota | Finalidade |
|---|---|---|
| `POST` | `/usuarios` | Cadastrar usuário |
| `GET` | `/usuarios` | Listar usuários |
| `GET` | `/usuarios/{usuario_id}` | Consultar usuário |
| `POST` | `/salas` | Cadastrar sala |
| `GET` | `/salas` | Listar salas, com filtro `apenas_ativas` |
| `GET` | `/salas/{sala_id}` | Consultar sala |
| `POST` | `/reservas` | Criar reserva |
| `GET` | `/reservas` | Listar reservas, com filtros por usuário, sala e status |
| `GET` | `/reservas/disponibilidade` | Consultar disponibilidade de sala e período |
| `GET` | `/reservas/{reserva_id}` | Consultar reserva |
| `POST` | `/reservas/{reserva_id}/cancelamento` | Cancelar reserva conforme as regras de estado |
| `POST` | `/reservas/{reserva_id}/conclusao` | Concluir reserva após o término |
| `GET` | `/health` | Verificar o funcionamento básico da API |
| `GET` | `/health/detalhes` | Consultar status, horário UTC e tempo de atividade |

Na criação de uma reserva, é necessário informar `usuario_id`, `sala_id`, `inicio` e `fim`. As datas devem conter indicação de fuso horário. O sistema impede horários sobrepostos para a mesma sala e permite períodos consecutivos sem sobreposição.

**Exemplo executável:** consulte o [guia de implantação](docs/implantacao.md), que gera datas futuras dinamicamente e demonstra o uso via PowerShell. As políticas limitam reservas a **4 horas**, **3 reservas ativas por usuário** e **90 dias de antecedência**.

Para testar a criação, cadastre primeiro um usuário e uma sala. A criação depende de ambos existirem e de a sala estar ativa.

## Testes e qualidade do código

```powershell
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
```

O workflow em `.github/workflows/ci.yml` executa as verificações automaticamente no GitHub Actions. Os testes utilizam bancos SQLite isolados e incluem cenários de API, persistência, transições de estado, eventos e concorrência na criação de reservas.

## Documentação arquitetural

- [Contexto e visão geral](docs/1-contexto.md)
- [Princípios SOLID no código](docs/4-solid.md)
- [Matriz de requisitos acadêmicos](docs/matriz-requisitos.md)
- [Guia de implantação e demonstração local](docs/implantacao.md)
- [Revisão final e evidências](docs/revisao-final.md)
- [Plano de testes de integração](docs/plano-testes-integracao.md)
- [Atributos de qualidade — ISO/IEC 25010:2023](docs/atributos-qualidade.md)
- [Evidências de Clean Code](docs/clean-code.md)
- [Padrão transversal: observabilidade](docs/7-transversal.md)
- [ADR-0001 — Arquitetura monolítica modular](adrs/0001-estrutura-geral.md)
- [ADR-0002 — Persistência SQLite](adrs/0002-persistencia-sqlite.md)
- [ADR-0003 — Serviço de reservas e State](adrs/0003-servico-reservas-e-state.md)
- [ADR-0004 — Observer e observabilidade](adrs/0004-observer-e-observabilidade.md)
- [ADR-0005 — Políticas de reserva com Strategy](adrs/0005-politicas-reserva-strategy.md)
- [C4 — Contexto](diagrams/c4-contexto.md)
- [C4 — Contêineres](diagrams/c4-conteineres.md)
- [C4 — Componentes](diagrams/c4-componentes.md)
- [Diagrama de sequência das reservas](diagrams/sequencia-reservas.md)
- [Diagrama de classes State](diagrams/classes-state-reserva.md)
- [Diagrama de classes Strategy](diagrams/classes-strategy-politicas.md)
- [Diagrama de classes Observer](diagrams/classes-observer-reservas.md)

## Organização e colaboração

O desenvolvimento é realizado por **cinco integrantes**, com responsabilidades distribuídas entre arquitetura e integração, persistência e cadastros, reservas e State, Strategy e SOLID, e Observer e observabilidade.

O trabalho é acompanhado por Issues e Pull Requests no GitHub. As alterações são desenvolvidas em branches específicas, revisadas e integradas à `main`.

## Situação do projeto

**Atualizado em 01/12/2026.** A API, a persistência SQLite, os cadastros, o serviço de reservas, o padrão State, o publicador Observer, o logging JSON, os health checks e os diagramas arquiteturais estão integrados à `main`.

**Verificações finais:** conferir CI após o merge, renderização dos diagramas e evidências de colaboração dos cinco integrantes. Desempenho e disponibilidade em produção não foram medidos.

O projeto tem finalidade acadêmica e não deve ser tratado como um serviço pronto para produção.
