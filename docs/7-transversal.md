# 7. Padrão transversal — Observabilidade

## 7.1 O que é e por que é transversal

Observabilidade é a capacidade de entender o que a aplicação está fazendo a partir do que ela emite: registros de log e informações de saúde. É um padrão **transversal** porque não pertence a uma funcionalidade específica: ela atravessa todas as camadas, e qualquer módulo (cadastros, reservas, políticas, persistência) pode emitir logs que seguem o mesmo formato.

No ReservaFácil ela é composta por três partes:

1. **Logs estruturados em JSON**, para que cada registro possa ser filtrado por campo.
2. **Observadores de eventos**, com registro de eventos em log; o observador de log e o de notificações internas são registrados no publicador configurado pela API.
3. **Health check detalhado**, que informa se a aplicação está no ar e há quanto tempo.

A decisão e as alternativas estão no [ADR-0004](../adrs/0004-observer-e-observabilidade.md).

## 7.2 Logs estruturados em JSON

`FormatadorJson` transforma cada registro do módulo `logging` em uma linha JSON, com `timestamp`, `nivel`, `logger` e `mensagem`. Campos passados em `extra` e o traceback de exceções entram como chaves adicionais. Usa apenas a biblioteca padrão do Python.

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

`configurar_logging()` não adiciona um segundo handler se já existir um com `FormatadorJson`, de modo que chamá-la mais de uma vez não duplica as linhas de log.

Arquivo: `app/infrastructure/logging_config.py` (PR #11)

```python
    if any(isinstance(h.formatter, FormatadorJson) for h in raiz.handlers):
        return
```

Link permanente: [app/infrastructure/logging_config.py, linhas 27-28](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/363820cbcfd505255cb8ca1fa9447065a025990f/app/infrastructure/logging_config.py#L27-L28)

### Ativação na aplicação

O formato JSON vale para a aplicação em execução, e não só para os testes do formatador: `configurar_logging()` é chamada no `lifespan` de `app/main.py`, antes da inicialização do banco.

Arquivo: `app/main.py` (PR #11)

```python
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    configurar_logging()
    obter_database().inicializar()
    yield
```

Link permanente: [app/main.py, linhas 14-17](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/363820cbcfd505255cb8ca1fa9447065a025990f/app/main.py#L14-L17)

Dois testes verificam isso em `tests/test_logging_aplicacao.py`: um confirma que subir a aplicação instala o handler JSON, e o outro confirma que um evento publicado pelo `ObservadorLogReserva` sai como linha JSON enquanto a aplicação está no ar.

Arquivo: `tests/test_logging_aplicacao.py` (PR #11)

```python
    with TestClient(app):
        assert len(_handlers_json()) == 1
        assert logging.getLogger().level == logging.INFO
```

Link permanente: [tests/test_logging_aplicacao.py, linhas 43-45](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/363820cbcfd505255cb8ca1fa9447065a025990f/tests/test_logging_aplicacao.py#L43-L45)

## 7.3 Observadores de eventos

Os eventos `reserva.criada` e `reserva.cancelada` são publicados pelo serviço de reservas (PR #19) após a gravação e entregues a todos os observadores registrados. A API registra ambos os observadores no mesmo publicador; um teste de integração verifica a criação e o cancelamento de uma reserva e as duas mensagens internas geradas.

Evidências: [publicação no serviço](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/7e9741316ad2a6880cea710bf59558794cc99a02/app/application/servico_reservas.py#L59-L84), [registro dos dois observadores na API](../app/api/dependencies.py) e [teste de integração das notificações](../tests/test_integracao_notificacoes.py).

O `ObservadorLogReserva` registra o evento com os dados em campos separados. Com o `FormatadorJson` ativo, cada campo vira uma chave do JSON.

Arquivo: `app/infrastructure/observador_log.py` (PR #10)

```python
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

Um teste confirma essa integração: o `ObservadorLogReserva` gera uma linha JSON com os campos do evento quando o `FormatadorJson` está ligado ao logger.

Arquivo: `tests/test_logging_config.py` (PR #11)

```python
    assert dados["mensagem"] == "evento_reserva"
    assert dados["tipo_evento"] == "reserva.criada"
    assert dados["ocorrido_em"] == "2026-11-23T10:00:00+00:00"
```

Link permanente: [tests/test_logging_config.py, linhas 82-84](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/363820cbcfd505255cb8ca1fa9447065a025990f/tests/test_logging_config.py#L82-L84)

## 7.4 Health check detalhado

`GET /health/detalhes` informa o status, o horário atual em UTC e o tempo de atividade em segundos. A rota foi criada à parte porque o teste do `GET /health` exige a resposta exata `{"status": "ok"}`.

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

A rota está registrada na aplicação principal.

Arquivo: `app/main.py` (PR #12)

```python
app.include_router(saude_router)
```

Link permanente: [app/main.py, linhas 35-35](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/363820cbcfd505255cb8ca1fa9447065a025990f/app/main.py#L35)

O `GET /health` original continua com a resposta exata esperada pelo teste existente.

Arquivo: `tests/test_health.py` (PR #1)

```python
    assert response.json() == {"status": "ok"}
```

Link permanente: [tests/test_health.py, linhas 12-12](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/363820cbcfd505255cb8ca1fa9447065a025990f/tests/test_health.py#L12)

## 7.5 Medidas observáveis

| Medida | Como observar | Evidência |
|---|---|---|
| Campos de cada evento no log | `tipo_evento`, `reserva_id`, `usuario_id`, `sala_id` e `ocorrido_em` como chaves do JSON | Seção 7.3 |
| Falha de observador registrada | Registro de nível `ERROR` com `exc_info` | Teste `test_falha_de_um_observador_nao_impede_os_demais`: [tests/test_publicador_eventos.py, linhas 88-92](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/363820cbcfd505255cb8ca1fa9447065a025990f/tests/test_publicador_eventos.py#L88-L92) |
| Tempo de atividade | Campo `uptime_segundos` de `GET /health/detalhes` | Seção 7.4 |
| Horário em UTC | Campo `horario_utc` com deslocamento zero | Teste `test_health_detalhes_informa_horario_em_utc`: [tests/test_saude.py, linhas 21-27](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/363820cbcfd505255cb8ca1fa9447065a025990f/tests/test_saude.py#L21-L27) |

## 7.6 Estado atual e limitações

- **Publicação real já integrada.** O serviço de reservas publica eventos de criação e cancelamento na `main` (PR #19). A API registra `ObservadorLogReserva` e `ObservadorNotificacaoInterna`, preservando o desacoplamento do serviço de reservas.
- **O health check não verifica o banco de dados.** A persistência SQLite já existe (Integrante 2), mas `GET /health/detalhes` ainda não a consulta.
- **Eventos em memória.** Se o processo cair, eventos e registro de observadores se perdem. Essa limitação e o trade-off estão descritos no ADR-0004.

O [diagrama de classes Observer](../diagrams/classes-observer-reservas.md) mostra os contratos e as implementações de observadores.
