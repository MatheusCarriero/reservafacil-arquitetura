# Evidências de Clean Code — ReservaFácil

## 1. Objetivo e escopo

Este documento reúne **evidências verificáveis de práticas de Clean Code** no ReservaFácil, projeto acadêmico de arquitetura de software. O foco é explicar *qual problema cada prática evita*, mostrar *onde está aplicada* e distinguir as práticas já observáveis de melhorias ainda pendentes.

As referências de código abaixo utilizam o commit `9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb`, integrado à branch `main` após o PR #22. Assim, os links permanecem estáveis mesmo que o código evolua.

**Limite da análise:** exemplos bem estruturados e testes automatizados são evidências de boas práticas, mas não comprovam ausência de dívida técnica, cumprimento integral de SOLID ou qualidade de produção.

## 2. Visão das práticas observadas

| Prática | Aplicação concreta no projeto | Benefício esperado | Evidência |
|---|---|---|---|
| Nomes que comunicam intenção | Métodos `_validar_periodo`, `_garantir_usuario`, `_garantir_sala_ativa`, `_aplicar_politicas` | Leitura do fluxo sem comentários explicativos a cada passo | [Serviço, linhas 139–178](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/app/application/servico_reservas.py#L139-L178) |
| Responsabilidades separadas | API recebe HTTP; serviço coordena o caso de uso; repositório cuida da persistência | Reduzir mistura entre transporte, regras de negócio e SQLite | [API](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/app/api/reservas.py#L77-L89), [serviço](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/app/application/servico_reservas.py#L59-L81), [repositório](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/app/infrastructure/repositorios/repositorio_reservas_sqlite.py#L29-L70) |
| Funções auxiliares com objetivo definido | Normalização do período, validação de horário e persistência das transições | Localizar e testar regras específicas | [Serviço, linhas 128–189](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/app/application/servico_reservas.py#L128-L189) |
| Evitar duplicação desnecessária | Mapeamento centralizado de exceções do domínio para respostas HTTP | Manter um ponto explícito para os códigos de erro | [API, linhas 24–33 e 70–74](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/app/api/reservas.py#L24-L33) |
| Modelos e contratos explícitos | `dataclass(frozen=True, slots=True)` e interfaces `Protocol` | Tornar os dados e as dependências mais previsíveis | [Modelos](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/app/domain/modelos.py#L26-L56), [contratos](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/app/domain/contratos.py#L33-L80) |
| Gerenciamento explícito de recursos | Context manager para `commit`, `rollback` e fechamento da conexão | Reduzir vazamentos e assegurar limpeza ao ocorrer erro | [Database, linhas 44–61](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/app/infrastructure/database.py#L44-L61) |
| Testes legíveis e reproduzíveis | Relógio controlado, banco temporário, testes nomeados por comportamento e parametrização | Identificar regressões e evitar dependência da hora real | [Fixtures do serviço](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/tests/test_servico_reservas.py#L36-L89), [testes parametrizados](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/tests/test_api_reservas.py#L105-L130) |

## 3. Exemplos comentados

### 3.1 Nomes expressivos e sequência legível

O método `ServicoReservas.criar()` apresenta as etapas de um caso de uso em ordem compreensível: normalizar datas, validar horário, verificar usuário e sala, aplicar políticas, persistir e publicar o evento. Cada passo recebe um nome que descreve sua finalidade.

```python
solicitacao = self._normalizar_periodo(solicitacao)
self._validar_horario(solicitacao.inicio, solicitacao.fim)
self._garantir_usuario(solicitacao.usuario_id)
self._garantir_sala_ativa(solicitacao.sala_id)
self._aplicar_politicas(solicitacao)
```

**Evidência:** [serviço de reservas, linhas 59–80](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/app/application/servico_reservas.py#L59-L80).

**Atualização (Issue #5):** no PR #29, `_aplicar_politicas` foi substituído por `_validador_de_politicas`, e as políticas passaram a rodar dentro da transação de criação. O trecho acima continua válido como registro do commit `9236cbe`; a refatoração está descrita em [Princípios SOLID, seção 4.6](4-solid.md).

**Por que é útil:** facilita localizar regras quando surge um problema, sem transformar a rota HTTP em uma sequência de validações específicas de negócio.

### 3.2 Separação de responsabilidades

- **API:** constrói a `SolicitacaoReserva`, chama o serviço e traduz os erros de domínio em códigos HTTP, sem executar consultas SQL diretamente.
- **Application:** `ServicoReservas` coordena o caso de uso e depende de contratos tipados.
- **Infrastructure:** `RepositorioReservasSQLite` implementa operações de persistência e proteção de concorrência.
- **Domain:** `Reserva` delega ao estado as transições de cancelamento e conclusão.

**Evidências:** [API](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/app/api/reservas.py#L77-L89), [construtor do serviço](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/app/application/servico_reservas.py#L36-L57), [repositório SQLite](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/app/infrastructure/repositorios/repositorio_reservas_sqlite.py#L29-L70) e [entidade Reserva](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/app/domain/modelos.py#L39-L56).

Esta organização também é uma decisão arquitetural documentada no [ADR-0001](../adrs/0001-estrutura-geral.md). **Não implica que todas as classes tenham uma única razão para mudar**, mas oferece uma separação concreta de preocupações.

### 3.3 Um lugar para regras e respostas de erro

As validações de datas residem em métodos específicos do serviço, e as exceções do domínio são mapeadas para respostas HTTP por `_STATUS_POR_ERRO` e `_erro_http`.

**Evidências:** [validações do período](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/app/application/servico_reservas.py#L128-L154), [mapeamento de erros](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/app/api/reservas.py#L24-L33) e [conversão para `HTTPException`](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/app/api/reservas.py#L70-L74).

**Trade-off:** o uso de `try/except` continua repetido em várias rotas. Um tratamento global pode ser estudado futuramente, mas não é necessário alterá-lo apenas para esta documentação.

### 3.4 Dados explícitos, estado controlado e contratos

`Reserva` é uma `dataclass` imutável, e os métodos `cancelar()` e `concluir()` delegam ao objeto State. O serviço tipa suas dependências com protocolos do domínio, permitindo fornecer implementações substitutas nos testes.

**Evidências:** [entidade e delegação](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/app/domain/modelos.py#L39-L56), [contratos](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/app/domain/contratos.py#L33-L80) e [inicialização do serviço](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/app/application/servico_reservas.py#L43-L57).

A existência desses contratos **não comprova, isoladamente, os cinco princípios SOLID**: esse levantamento faz parte da [Issue #5](https://github.com/MatheusCarriero/reservafacil-arquitetura/issues/5).

### 3.5 Tratamento seguro de conexões

A classe `Database` disponibiliza `conectar()` com `@contextmanager`. Ao finalizar uma operação, realiza `commit`; diante de erro, executa `rollback`; e fecha a conexão no bloco `finally`.

**Evidência:** [gerenciamento de conexões, linhas 44–61](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/app/infrastructure/database.py#L44-L61).

Esse padrão reduz a necessidade de repetir lógica de limpeza em cada repositório. Não substitui, por si só, testes de recuperação de falhas mais amplos.

### 3.6 Testabilidade e comportamento documentado por testes

O código permite injetar um relógio de teste e outras dependências no serviço. As fixtures usam `tmp_path`, e os testes possuem nomes que explicitam o comportamento esperado. A parametrização cobre diferentes entradas inválidas com menor repetição de código de teste.

**Evidências:** [relógio e fixtures isoladas](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/tests/test_servico_reservas.py#L36-L89), [erros sem persistência](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/tests/test_servico_reservas.py#L201-L221), [parametrização de erros HTTP](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/tests/test_api_reservas.py#L105-L130).

Os testes do serviço utilizam **uma política simulada que rejeita reservas**. As políticas concretas Strategy e seus testes de integração e de API foram adicionados nos PRs #23 e #29 ([ADR-0005](../adrs/0005-politicas-reserva-strategy.md)).

## 4. Verificação contínua de qualidade

O workflow do GitHub Actions executa `ruff check`, `ruff format --check` e `pytest` em PRs para `main` e nos pushes da branch principal.

- **Evidência de configuração:** [`.github/workflows/ci.yml`, linhas 4–5 e 33–40](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/.github/workflows/ci.yml#L33-L40).
- **Execução de referência:** [GitHub Actions — merge do PR #22](https://github.com/MatheusCarriero/reservafacil-arquitetura/actions/runs/46562454529), com **100 testes aprovados**, verificação do Ruff aprovada e **um aviso de depreciação** no `TestClient` (não bloqueante).

O Ruff verifica aspectos de estilo e formatação; ele não julga automaticamente clareza de nomes, desenho de classes ou correção de regras de negócio. Por isso, revisão humana e testes continuam necessários.

## 5. Limitações e oportunidades de melhoria

| Ponto | Situação atual | Próxima ação razoável |
|---|---|---|
| Políticas Strategy | Três políticas concretas conectadas à API e testadas, inclusive com pedidos simultâneos (PRs #23 e #29) | Revisar e integrar os PRs #23, #25, #26 e #29 (Issue #5) |
| Observer de notificação | `ObservadorNotificacaoInterna` existe, mas não está registrado no publicador configurado para a API | Integrar e testar no fluxo real (Issue #6) |
| Tratamento HTTP | A conversão de erros está centralizada, mas há `try/except` semelhante em mais de um endpoint | Considerar simplificação apenas se houver benefício claro e testes de regressão |
| Qualidade automatizada | Testes e Ruff aprovados; há aviso de depreciação relacionado ao `TestClient` | Acompanhar compatibilidade das dependências, sem atualização desnecessária antes da entrega |
| Evidências finais | Clean Code documentado neste arquivo, pendente de revisão e merge | Conferir links, atualizar matriz e integrar por PR |

## 6. Conclusão

O código atual apresenta boas práticas concretas de legibilidade, separação de responsabilidades, controle explícito de recursos, dependências substituíveis e testes reproduzíveis. Essas práticas sustentam principalmente a **manutenibilidade e a testabilidade**, conforme discutido em [Atributos de qualidade](atributos-qualidade.md).

A conclusão acadêmica sobre Clean Code deverá considerar a revisão do grupo e as entregas que faltam, especialmente a integração das políticas Strategy (PRs #23, #25, #26 e #29) e a integração final do Observer. Não se declara que o sistema está livre de problemas ou pronto para produção.

## 7. Documentos relacionados

- [README do projeto](../README.md).
- [Matriz de requisitos acadêmicos](matriz-requisitos.md).
- [Atributos de qualidade](atributos-qualidade.md).
- [ADR-0001 — Arquitetura em camadas](../adrs/0001-estrutura-geral.md).
- [Plano de testes de integração](plano-testes-integracao.md).
