# ADR-0004 — Observer e observabilidade

**Status:** Implementado — Observer e observabilidade integrados; composição dos dois observadores concluída nesta finalização.

**Data:** 30/11/2026

**Responsável:** Maria Eduarda Camargo (Integrante 5)

**Issue:** [#6](https://github.com/MatheusCarriero/reservafacil-arquitetura/issues/6)

**PRs de implementação:**

- [#9](https://github.com/MatheusCarriero/reservafacil-arquitetura/pull/9) — publicador de eventos em memória (integrado ao `main`)
- [#10](https://github.com/MatheusCarriero/reservafacil-arquitetura/pull/10) — observadores de log e de notificação interna (integrado ao `main`)
- [#11](https://github.com/MatheusCarriero/reservafacil-arquitetura/pull/11) — logs estruturados em JSON e ativação na inicialização da aplicação (integrado à `main`)
- [#12](https://github.com/MatheusCarriero/reservafacil-arquitetura/pull/12) — rota de health check detalhado e registro na aplicação (integrado à `main`)

## Contexto

O ReservaFácil é um monolito modular em camadas com SQLite. Quando uma reserva é criada ou cancelada, outras partes do sistema precisam ser informadas (registro em log, notificações internas) sem que o serviço de reservas conheça cada uma delas.

Os contratos já existiam em `app/domain/contratos.py` (PR #7): `ObservadorReserva.notificar(evento)` e `PublicadorEventosReserva.registrar(observador)` / `publicar(evento)`, além dos eventos `reserva.criada` e `reserva.cancelada` em `app/domain/eventos.py`. Faltavam as implementações concretas e a observabilidade da aplicação (logs analisáveis e verificação de saúde).

## Decisão

1. **Publicador síncrono em memória.** `PublicadorEventosEmMemoria` guarda a lista de observadores e entrega cada evento a todos, em ordem de registro.
2. **Falha isolada por observador.** Se um observador lançar exceção, o erro é registrado com `logger.exception()` e os demais observadores continuam recebendo o evento.
3. **Dois observadores independentes.** `ObservadorLogReserva` grava o evento em log com os dados em campos separados (`extra`). `ObservadorNotificacaoInterna` monta uma mensagem por tipo de evento e a guarda para consulta. Ambos estão implementados e registrados no publicador configurado na API, sem dependência do serviço em relação às classes concretas.
4. **Logs estruturados em JSON com a biblioteca padrão.** `FormatadorJson` e `configurar_logging()` fazem cada registro sair como uma linha JSON, incluindo campos extras e traceback. A configuração é ativada no `lifespan` de `app/main.py`, antes da inicialização do banco.
5. **Health check detalhado em rota separada.** `GET /health/detalhes` informa status, horário em UTC e tempo de atividade. O `GET /health` original não foi alterado, porque o teste existente exige a resposta exata `{"status": "ok"}`.

## Alternativas consideradas

- **Chamada direta do serviço de reservas aos consumidores.** Descartada: o serviço passaria a conhecer log, notificação e qualquer consumidor futuro, aumentando o acoplamento e exigindo alterar o serviço a cada novo consumidor.
- **Fila ou mensageria externa (por exemplo RabbitMQ ou Celery).** Descartada: adiciona infraestrutura e operação desproporcionais para um monolito com SQLite e sem frontend.
- **Publicação assíncrona (threads ou asyncio).** Descartada por ora: acrescenta concorrência e ordem não determinística de entrega sem necessidade demonstrada. Pode ser reavaliada se algum observador se mostrar lento.
- **Biblioteca externa de logs estruturados (por exemplo structlog).** Descartada: o `logging` da biblioteca padrão com um formatador pequeno atende ao requisito, sem nova dependência.

## Consequências positivas

- O serviço de reservas depende só do contrato `PublicadorEventosReserva`, e novos observadores entram com `registrar()`, sem alterar o publicador (Open/Closed e Dependency Inversion).
- Um observador com defeito não impede os demais nem quebra quem publica o evento.
- Os logs em JSON podem ser filtrados por campo (`tipo_evento`, `reserva_id`, `sala_id`) por qualquer ferramenta de análise.
- Os observadores e o publicador são testáveis isoladamente, sem banco de dados e sem o serviço de reservas.
- Os testes de `tests/test_logging_aplicacao.py` verificam que a aplicação em execução realmente emite logs em JSON, e não apenas o formatador isolado.

## Consequências negativas

- **Eventos não são duráveis.** A lista de observadores e os eventos vivem em memória; se o processo cair, nada é reentregue.
- **Entrega síncrona.** Um observador lento atrasa quem publica o evento, porque `notificar()` é chamado no mesmo fluxo.
- **Captura ampla de exceção.** `except Exception` evita que uma falha se espalhe, mas pode esconder defeitos se ninguém ler os logs. A mitigação é o registro com traceback.
- **Sem repetição de tentativa.** Um evento que falhou para um observador não é reenviado.
- O health check detalhado ainda não verifica o banco de dados.

## Trade-off arquitetural assumido

**Simplicidade e baixo acoplamento em troca de durabilidade e desempenho de entrega.** A escolha por um publicador em memória e síncrono mantém o código pequeno, testável e sem infraestrutura extra, ao custo de não garantir entrega após uma falha do processo e de acoplar o tempo de resposta ao observador mais lento. Para o escopo acadêmico (monolito com SQLite), o grupo considera esse custo aceitável.

## Pendências

- O serviço de reservas publica `reserva.criada` e `reserva.cancelada` após a persistência (PR #19). O publicador da API registra os observadores de log e de notificação interna; o fluxo foi validado por [teste de integração](../tests/test_integracao_notificacoes.py).
- Verificação do banco no health check. A persistência SQLite já existe (Integrante 2), mas `GET /health/detalhes` ainda não a consulta.
- Os atributos de qualidade já foram documentados em [atributos-qualidade.md](../docs/atributos-qualidade.md); permanecem sem medição quantitativa de desempenho e disponibilidade.

## Evidências

> Os trechos abaixo provêm do repositório. Os links permanentes usam hashes de commits para preservar as evidências após novos merges.

### E1 — Publicador síncrono em memória, com falha isolada

Arquivo: `app/infrastructure/publicador_eventos.py` (PR #9)

```python
def publicar(self, evento: EventoReserva) -> None:
    for observador in self._observadores:
        try:
            observador.notificar(evento)
        except Exception:
            # Captura ampla de propósito: um observador com defeito não
            # pode impedir os demais nem quebrar quem publicou o evento.
            logger.exception(
                "Falha ao notificar observador %s para o evento %s",
                type(observador).__name__,
                evento.tipo,
            )
```

Link permanente: [app/infrastructure/publicador_eventos.py, linhas 16-27](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/363820cbcfd505255cb8ca1fa9447065a025990f/app/infrastructure/publicador_eventos.py#L16-L27)

Este trecho sustenta: entrega síncrona a todos os observadores, isolamento de falha, registro com traceback e ausência de nova tentativa.

### E2 — Lista de observadores em memória

Arquivo: `app/infrastructure/publicador_eventos.py` (PR #9)

```python
self._observadores: list[ObservadorReserva] = []
```

Link permanente: [app/infrastructure/publicador_eventos.py, linhas 11-11](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/363820cbcfd505255cb8ca1fa9447065a025990f/app/infrastructure/publicador_eventos.py#L11)

Este trecho sustenta: os observadores e a entrega vivem só em memória.

### E3 — Observador de log com campos separados

Arquivo: `app/infrastructure/observador_log.py` (PR #10)

```python
class ObservadorLogReserva:
    def notificar(self, evento: EventoReserva) -> None:
        logger.info(
            "evento_reserva",
            extra={
                "tipo_evento": evento.tipo.value,
                "reserva_id": evento.reserva_id,
                "usuario_id": evento.usuario_id,
                "sala_id": evento.sala_id,
                "ocorrido_em": evento.ocorrido_em.isoformat(),
            },
        )
```

Link permanente: [app/infrastructure/observador_log.py, linhas 8-19](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/363820cbcfd505255cb8ca1fa9447065a025990f/app/infrastructure/observador_log.py#L8-L19)

Este trecho sustenta: o observador de log registra o evento com os dados em campos separados.

### E4 — Observador de notificação interna

Arquivo: `app/infrastructure/observador_notificacao.py` (PR #10)

```python
class ObservadorNotificacaoInterna:
    def __init__(self) -> None:
        self._notificacoes: list[str] = []

    @property
    def notificacoes(self) -> tuple[str, ...]:
        return tuple(self._notificacoes)
```

Link permanente: [app/infrastructure/observador_notificacao.py, linhas 13-19](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/363820cbcfd505255cb8ca1fa9447065a025990f/app/infrastructure/observador_notificacao.py#L13-L19)

Este trecho sustenta: a notificação interna guarda mensagens e as expõe somente para leitura.

### E5 — Log em JSON com a biblioteca padrão

Arquivo: `app/infrastructure/logging_config.py` (PR #11)

```python
        for chave, valor in record.__dict__.items():
            if chave not in _ATRIBUTOS_PADRAO:
                dados[chave] = valor
        if record.exc_info:
            dados["excecao"] = self.formatException(record.exc_info)
        return json.dumps(dados, ensure_ascii=False, default=str)
```

Link permanente: [app/infrastructure/logging_config.py, linhas 16-21](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/363820cbcfd505255cb8ca1fa9447065a025990f/app/infrastructure/logging_config.py#L16-L21)

Este trecho sustenta: campos extras e traceback entram no JSON, sem biblioteca externa.

### E6 — Health check detalhado sem alterar `/health`

Arquivo: `app/api/saude.py` (PR #12)

```python
@router.get("/health/detalhes")
def health_detalhes() -> dict[str, str | int]:
    return {
        "status": "ok",
        "horario_utc": datetime.now(UTC).isoformat(),
        "uptime_segundos": int(monotonic() - _INICIO),
    }
```

Link permanente: [app/api/saude.py, linhas 11-17](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/363820cbcfd505255cb8ca1fa9447065a025990f/app/api/saude.py#L11-L17)

Este trecho sustenta: a rota nova devolve status, horário em UTC e tempo de atividade. O `GET /health` original continua em `app/main.py` e devolve `{"status": "ok"}`, exigido por `tests/test_health.py`.

### E7 — Teste de que a falha de um observador não impede os demais

Arquivo: `tests/test_publicador_eventos.py` (PR #9)

```python
    assert antes.recebidos == [evento]
    assert depois.recebidos == [evento]
    assert len(caplog.records) == 1
    registro = caplog.records[0]
    assert registro.levelno == logging.ERROR
```

Link permanente: [tests/test_publicador_eventos.py, linhas 88-92](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/363820cbcfd505255cb8ca1fa9447065a025990f/tests/test_publicador_eventos.py#L88-L92)

Este trecho sustenta: o observador anterior e o posterior à falha recebem o evento, e a falha gera um único registro de nível ERROR.

### E8 — Logs em JSON ativados na inicialização da aplicação

Arquivo: `app/main.py` (PR #11)

```python
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    configurar_logging()
    obter_database().inicializar()
    yield
```

Link permanente: [app/main.py, linhas 14-17](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/363820cbcfd505255cb8ca1fa9447065a025990f/app/main.py#L14-L17)

Este trecho sustenta: `configurar_logging()` roda ao subir a aplicação, antes da inicialização do banco.

### E9 — Rota de health detalhado registrada na aplicação

Arquivo: `app/main.py` (PR #12)

```python
app.include_router(saude_router)
```

Link permanente: [app/main.py, linhas 35-35](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/363820cbcfd505255cb8ca1fa9447065a025990f/app/main.py#L35)

Este trecho sustenta: `GET /health/detalhes` faz parte da aplicação principal.

### E10 — Eventos publicados pelo serviço de reservas

O serviço de reservas publica `reserva.criada` após inserir uma reserva e `reserva.cancelada` após atualizar seu estado.

- [Criação e publicação de evento, PR #19](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/7e9741316ad2a6880cea710bf59558794cc99a02/app/application/servico_reservas.py#L59-L84).
- [Cancelamento e publicação de evento, PR #19](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/7e9741316ad2a6880cea710bf59558794cc99a02/app/application/servico_reservas.py#L115-L122).
- [Configuração atual do publicador na API](../app/api/dependencies.py): os dois observadores são registrados.
- [Teste de integração das notificações internas](../tests/test_integracao_notificacoes.py): criação e cancelamento de reserva geram mensagens sem envio externo e sem persistência das notificações.

[Diagrama de classes Observer](../diagrams/classes-observer-reservas.md).
