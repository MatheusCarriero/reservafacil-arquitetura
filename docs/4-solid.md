# 4. Princípios SOLID

Este documento mostra onde cada princípio SOLID aparece no código do ReservaFácil e qual problema ele resolveu ou evitou. A teoria não é repetida: cada seção traz o trecho real, o link permanente com o hash do commit e o efeito no projeto.

Os links que apontam para os commits `2114eaa` e `be27550` correspondem às políticas Strategy dos PRs #23 e #28. Os demais apontam para a `main` no commit `9236cbe`.

## 4.1 SRP — Princípio da Responsabilidade Única

**Onde:** cada camada e cada classe tem um único motivo para mudar.

- As rotas HTTP só convertem a requisição, chamam o serviço e traduzem exceções em códigos HTTP.
- O `ServicoReservas` coordena o caso de uso.
- O repositório cuida do SQL.
- Cada política cuida de uma única regra.

Arquivo: `app/api/reservas.py` (PR #19)

```python
@router.post("", response_model=ReservaSaida, status_code=status.HTTP_201_CREATED)
def criar_reserva(dados: ReservaEntrada, servico: Servico) -> ReservaSaida:
    solicitacao = SolicitacaoReserva(
        usuario_id=dados.usuario_id,
        sala_id=dados.sala_id,
        inicio=dados.inicio,
        fim=dados.fim,
    )
    try:
        reserva = servico.criar(solicitacao)
    except _ERROS_TRATADOS as error:
        raise _erro_http(error) from error
    return _resposta(reserva)
```

Link permanente: [app/api/reservas.py, linhas 77-89](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/app/api/reservas.py#L77-L89)

Arquivo: `app/domain/politicas_reserva.py` (PR #23)

```python
class PoliticaDuracaoMaxima:
    """Recusa reservas mais longas que o limite configurado."""
    ...
        if solicitacao.fim - solicitacao.inicio > self.duracao_maxima:
            raise ReservaRejeitadaPorPoliticaError(...)
```

Link permanente: [app/domain/politicas_reserva.py, linhas 27-44](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/2114eaa66a41d055d8621cdf6029544355d3c59e/app/domain/politicas_reserva.py#L27-L44)

**Efeito:**

- A rota não tem nenhuma regra de negócio. As regras de reserva são testadas sem subir a API (`tests/test_servico_reservas.py`), e a API é testada só quanto aos códigos HTTP (`tests/test_api_reservas.py`).
- Mudar o limite de duração mexe apenas em `PoliticaDuracaoMaxima` ou no valor configurado, sem tocar nas outras regras.

## 4.2 OCP — Princípio Aberto/Fechado

**Onde:** o `ServicoReservas` está fechado para modificação e aberto para extensão por novas políticas. Ele aplica qualquer `PoliticaReserva` recebida, sem conhecer as classes concretas.

Arquivo: `app/application/servico_reservas.py` (PR #28)

```python
    def _validador_de_politicas(
        self,
        solicitacao: SolicitacaoReserva,
    ) -> ValidadorContextoReserva | None:
        if not self._politicas:
            return None

        def validar(contexto: ContextoPoliticaReserva) -> None:
            for politica in self._politicas:
                politica.validar(solicitacao, contexto)

        return validar
```

Link permanente: [app/application/servico_reservas.py, linhas 172-185](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/be275504dd8cbacd19772a856d0a5b5c7f3a93ec/app/application/servico_reservas.py#L172-L185)

O laço sobre as políticas não conhece nenhuma classe concreta. Incluir, remover ou trocar uma política não exige alterar esse método: a escolha fica em `obter_politicas_reserva()`. O método foi reescrito uma única vez, na refatoração descrita na seção 4.6, para rodar dentro da transação, e não por causa de uma política nova.

Link permanente: [app/api/dependencies.py, linhas 57-79](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/be275504dd8cbacd19772a856d0a5b5c7f3a93ec/app/api/dependencies.py#L57-L79)

O mesmo princípio aparece no padrão State. A classe base `EstadoReserva` bloqueia todas as transições, e um novo estado é uma nova subclasse que sobrescreve só o que permite.

Link permanente: [app/domain/estados_reserva.py, linhas 28-67](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/app/domain/estados_reserva.py#L28-L67)

**Efeito:**

- Uma nova regra de uso (por exemplo, horário de funcionamento) é uma nova classe registrada em um único lugar, e os testes existentes do serviço continuam valendo.
- Sem esse desenho, cada regra seria um `if` a mais dentro do `ServicoReservas`, e o serviço precisaria ser modificado e retestado a cada mudança de regra.

## 4.3 LSP — Princípio da Substituição de Liskov

**Onde:** implementações diferentes do mesmo contrato são trocadas sem que o código que as usa perceba.

As três políticas são usadas pelo mesmo tipo `PoliticaReserva`, e o serviço se comporta corretamente com qualquer uma, com várias ou com nenhuma:

Arquivo: `tests/test_politicas_reserva.py` (PR #23)

```python
def test_politicas_sao_intercambiaveis_pelo_contrato():
    politicas: list[PoliticaReserva] = [
        PoliticaDuracaoMaxima(timedelta(hours=4)),
        PoliticaLimiteReservasAtivas(3),
        PoliticaAntecedenciaMaxima(timedelta(days=90), lambda: AGORA),
    ]

    for politica in politicas:
        politica.validar(solicitar(), SEM_RESERVAS)
```

Link permanente: [tests/test_politicas_reserva.py, linhas 111-119](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/2114eaa66a41d055d8621cdf6029544355d3c59e/tests/test_politicas_reserva.py#L111-L119)

Link permanente da troca de estratégia no serviço: [tests/test_integracao_politicas.py, linhas 108-127](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/be275504dd8cbacd19772a856d0a5b5c7f3a93ec/tests/test_integracao_politicas.py#L108-L127)

O repositório também é substituível. Um teste troca o `RepositorioReservasSQLite` por uma subclasse que simula uma alteração concorrente, e o serviço continua respeitando o contrato, recusando a transição:

Link permanente: [tests/test_servico_reservas.py, linhas 277-297](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/tests/test_servico_reservas.py#L277-L297)

Os estados seguem a mesma regra. Toda subclasse de `EstadoReserva` devolve uma nova `Reserva` ou levanta `TransicaoReservaInvalidaError`, como a base, e nunca uma exceção diferente ou um valor de outro tipo.

**Efeito:**

- Os testes usam implementações reais e substitutas sem adaptar o serviço.
- Uma nova política ou um novo repositório que respeite o contrato funciona sem tratamento especial.

## 4.4 ISP — Princípio da Segregação de Interfaces

**Onde:** os contratos de políticas e de eventos em `app/domain/contratos.py` têm um ou dois métodos cada, separados por papel, em vez de uma interface única de "serviços".

Arquivo: `app/domain/contratos.py`

```python
class PoliticaReserva(Protocol):
    def validar(
        self,
        solicitacao: SolicitacaoReserva,
        contexto: ContextoPoliticaReserva,
    ) -> None: ...


class ObservadorReserva(Protocol):
    def notificar(self, evento: EventoReserva) -> None: ...


class PublicadorEventosReserva(Protocol):
    def registrar(self, observador: ObservadorReserva) -> None: ...

    def publicar(self, evento: EventoReserva) -> None: ...
```

Link permanente: [app/domain/contratos.py, linhas 69-84](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/be275504dd8cbacd19772a856d0a5b5c7f3a93ec/app/domain/contratos.py#L69-L84)

**Efeito:**

- Uma política implementa apenas `validar`, e um observador apenas `notificar`. Nenhuma classe precisa implementar métodos que não usa.
- Quem publica eventos depende só de `PublicadorEventosReserva`, e não precisa saber quais observadores existem nem como eles notificam.
- Os testes criam observadores e políticas falsos com um único método (`ObservadorGravador`, `PoliticaQueRejeita`).

**Limite da evidência:** os repositórios são divididos por agregado (`RepositorioUsuarios`, `RepositorioSalas` e `RepositorioReservas`), mas cada um é mais largo do que o uso que o `ServicoReservas` faz dele. O serviço usa apenas `obter` dos repositórios de usuários e de salas, que também oferecem `criar` e `listar`. Por isso, a evidência de ISP está nos contratos de políticas e de eventos, e não nos repositórios (ver seção 4.7).

## 4.5 DIP — Princípio da Inversão de Dependências

**Onde:** o `ServicoReservas`, da camada Application, depende apenas das abstrações do domínio. As classes concretas (SQLite, publicador em memória e políticas) são escolhidas na composição da aplicação.

Arquivo: `app/application/servico_reservas.py`

```python
    def __init__(
        self,
        reservas: RepositorioReservas,
        usuarios: RepositorioUsuarios,
        salas: RepositorioSalas,
        publicador: PublicadorEventosReserva,
        politicas: Sequence[PoliticaReserva] = (),
        relogio: Relogio = relogio_utc,
    ) -> None:
```

Link permanente: [app/application/servico_reservas.py, linhas 44-58](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/be275504dd8cbacd19772a856d0a5b5c7f3a93ec/app/application/servico_reservas.py#L44-L58)

A composição, com as classes concretas, fica em `app/api/dependencies.py`:

Link permanente: [app/api/dependencies.py, linhas 72-79](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/be275504dd8cbacd19772a856d0a5b5c7f3a93ec/app/api/dependencies.py#L72-L79)

**Efeito:**

- `app/application/servico_reservas.py` não importa nada de `app/infrastructure/`. Trocar o SQLite por outro banco exigiria uma nova implementação de `RepositorioReservas`, sem alterar o serviço (ver ADR-0001 e ADR-0002).
- O relógio também é uma dependência injetada. Por isso, as regras de horário ("não reservar no passado", "cancelar antes do início") são testadas com um relógio fixo, sem depender da hora real.

## 4.6 Refatoração realizada: políticas dentro da transação

Durante a Issue #5, o código de aplicação das políticas foi refatorado (PR #28).

**Antes** (commit `9236cbe`): o serviço contava as reservas ativas em uma consulta separada e aplicava as políticas antes de chamar o repositório.

```python
    def _aplicar_politicas(self, solicitacao: SolicitacaoReserva) -> None:
        if not self._politicas:
            return
        contexto = ContextoPoliticaReserva(
            quantidade_reservas_ativas_usuario=(
                self._reservas.contar_ativas_por_usuario(solicitacao.usuario_id)
            ),
        )
        for politica in self._politicas:
            politica.validar(solicitacao, contexto)
```

Link permanente: [app/application/servico_reservas.py, linhas 169-178](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/9236cbef2b2aef87a2f321ce2eb1b9ee45e517bb/app/application/servico_reservas.py#L169-L178)

**Depois** (commit `be27550`): o serviço entrega ao repositório uma função que aplica as políticas, e o repositório a executa dentro do `BEGIN IMMEDIATE`, com a contagem feita na mesma transação.

Links permanentes: [servico_reservas.py, linhas 172-185](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/be275504dd8cbacd19772a856d0a5b5c7f3a93ec/app/application/servico_reservas.py#L172-L185) e [repositorio_reservas_sqlite.py, linhas 54-82](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/be275504dd8cbacd19772a856d0a5b5c7f3a93ec/app/infrastructure/repositorios/repositorio_reservas_sqlite.py#L54-L82)

**Code smell removido:** condição de corrida entre a leitura da contagem e a gravação (*check-then-act*). Duas requisições simultâneas liam a mesma contagem e ambas passavam pelo limite.

**Princípios envolvidos:**

- O **DIP** foi preservado: o serviço continua sem conhecer o SQLite, porque recebe só o contrato `RepositorioReservas`, que ganhou um parâmetro opcional.
- O **SRP** ficou mais claro: o repositório cuida da atomicidade, e o serviço cuida de quais regras aplicar.
- O **OCP** foi mantido: as políticas continuam plugáveis.

**Efeito medido:** o teste `test_limite_e_respeitado_com_pedidos_simultaneos` dispara 8 pedidos simultâneos com limite 1. Para comprovar o risco, o código novo foi alterado de propósito: as políticas foram movidas para antes da trava, com um atraso de 50 ms para tornar a corrida reproduzível. Nessa versão alterada, o teste falhou em 10 de 10 execuções. Com o código entregue, passou em 10 de 10.

## 4.7 Limitações

- O `ServicoReservas` ainda reúne vários casos de uso (criar, cancelar, concluir e consultar). Se crescer, pode ser dividido por caso de uso, o que reforçaria o SRP.
- Os repositórios são mais largos que o uso do `ServicoReservas`: ele só consulta usuários e salas, mas os contratos também oferecem criação e listagem. Uma divisão em contratos de leitura e de escrita reforçaria o ISP. Hoje ela não foi feita porque as rotas de cadastro usam os mesmos contratos.
- A composição em `dependencies.py` usa os valores padrão das políticas no código. Eles ainda não podem ser configurados por variável de ambiente.
