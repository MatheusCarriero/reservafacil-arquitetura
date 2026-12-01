# ADR-0005 — Políticas de reserva com Strategy

**Status:** Implementado — políticas Strategy na `main` (PRs #23 e #29), com documentação no PR #26.

**Data:** 30/11/2026

**Responsável:** Luiz Felipe (Integrante 4)

**Issue:** [#5](https://github.com/MatheusCarriero/reservafacil-arquitetura/issues/5)

## Contexto

Além das regras fixas de uma reserva (sala existente e ativa, período válido e horário livre, decididas no [ADR-0003](0003-servico-reservas-e-state.md)), o ReservaFácil precisa de **regras de uso** que a organização pode querer ajustar:

- uma reserva não deve ocupar a sala por tempo demais;
- um usuário não deve acumular reservas e bloquear salas para os demais;
- não faz sentido reservar com meses de antecedência.

Essas regras mudam com mais frequência do que as regras fixas. Novas regras também podem surgir, por exemplo horário de funcionamento ou capacidade mínima. Se cada regra fosse um `if` dentro do `ServicoReservas`, toda mudança exigiria alterar e retestar o serviço inteiro.

Havia ainda um risco registrado no ADR-0003 e no plano de testes. As políticas eram avaliadas **antes** da transação que grava a reserva. Por isso, um limite por usuário podia ser contornado com pedidos simultâneos: todos liam a mesma contagem antes de qualquer um gravar.

## Decisão

### 1. Cada política é uma estratégia

Adotar o padrão **Strategy** (comportamental), seguindo o contrato `PoliticaReserva` já definido em `app/domain/contratos.py`:

```python
class PoliticaReserva(Protocol):
    def validar(
        self,
        solicitacao: SolicitacaoReserva,
        contexto: ContextoPoliticaReserva,
    ) -> None: ...
```

Três estratégias concretas, em `app/domain/politicas_reserva.py`:

| Estratégia | Regra | Valor padrão |
|---|---|---|
| `PoliticaDuracaoMaxima` | A reserva não pode durar mais que o limite | 4 horas |
| `PoliticaLimiteReservasAtivas` | O usuário não pode ter mais reservas no estado `ativa` que o limite | 3 reservas |
| `PoliticaAntecedenciaMaxima` | A reserva não pode começar além do limite a partir de agora | 90 dias |

Uma política que recusa a solicitação levanta `ReservaRejeitadaPorPoliticaError`, que a API devolve como **422**. Os valores são validados no construtor: limite zero ou duração negativa são recusados.

### 2. O serviço conhece apenas o contrato

O `ServicoReservas` recebe uma sequência de `PoliticaReserva` pelo construtor e aplica todas, sem saber quais são. As estratégias concretas e seus valores são escolhidos em um único lugar, a função `obter_politicas_reserva()` em `app/api/dependencies.py`. Assim, incluir, remover ou trocar uma política não altera o serviço.

### 3. As políticas rodam dentro da transação de criação

`RepositorioReservas.criar_se_disponivel` passa a aceitar um parâmetro opcional, `validar_contexto`. O repositório:

1. abre a transação com `BEGIN IMMEDIATE`;
2. calcula o `ContextoPoliticaReserva` (reservas ativas do usuário) com essa mesma conexão;
3. chama `validar_contexto`, que aplica as políticas;
4. só então verifica o conflito de horário e insere.

Se uma política recusar, a exceção desfaz a transação. Como a contagem e a gravação acontecem sob o mesmo bloqueio, pedidos simultâneos do mesmo usuário são avaliados um de cada vez. O parâmetro é opcional, então quem chama o método sem políticas continua funcionando como antes.

## Alternativas consideradas

### Condicionais dentro do ServicoReservas

Descartada porque cada regra nova exigiria modificar o serviço, o que contraria o princípio Aberto/Fechado. Também misturaria regras de uso (que mudam) com regras fixas (que não mudam).

### Uma única classe de políticas com todos os limites

Descartada porque juntaria regras independentes em uma classe com vários motivos para mudar, contrariando a Responsabilidade Única. Testar ou desligar uma regra isoladamente também ficaria difícil.

### Avaliar as políticas antes da transação, como antes

Descartada porque permite contornar o limite por usuário com pedidos simultâneos. Para comprovar, as políticas foram movidas para antes do bloqueio, com um pequeno atraso para tornar a corrida reproduzível. Nessa condição, o teste com 8 pedidos simultâneos falhou em 10 de 10 execuções. Com a decisão adotada, passou em 10 de 10.

### Chain of Responsibility

Descartada porque não há necessidade de uma política decidir se a próxima roda: todas devem ser aplicadas, e qualquer recusa basta. Uma sequência simples de estratégias atende sem o encadeamento entre objetos.

## Consequências positivas

- Uma nova política é uma nova classe, registrada em `obter_politicas_reserva()`, sem alterar o `ServicoReservas`.
- Cada política é pequena e testada isoladamente, com relógio injetado quando depende da hora.
- As políticas são intercambiáveis: os testes trocam a estratégia do serviço e verificam que a mesma solicitação passa a ser aceita ou recusada.
- O limite de reservas por usuário é respeitado mesmo com pedidos simultâneos.

## Consequências negativas

- Mais classes e mais um nível de indireção: para saber por que uma reserva foi recusada, é preciso olhar a lista configurada em `dependencies.py`.
- As políticas rodam enquanto o SQLite está bloqueado para escrita. Elas são rápidas, mas uma política lenta (por exemplo, que consultasse um serviço externo) atrasaria todas as criações de reserva.
- O contrato do repositório ficou um pouco mais complexo, com o parâmetro `validar_contexto`.
- O limite conta reservas no estado `ativa`. Uma reserva que já terminou, mas não foi concluída pela rota de conclusão, continua contando até ser concluída (ver ADR-0003).
- Os valores padrão estão no código. Mudá-los exige um novo deploy, porque ainda não há configuração por variável de ambiente.
- `PoliticaAntecedenciaMaxima` recebe o relógio na composição (`relogio_utc`), separado do relógio do `ServicoReservas`. Em produção os dois são o mesmo relógio real; nos testes, cada um recebe o seu relógio fixo.
- `contar_ativas_por_usuario` continua no contrato do repositório, para consultas e testes, mas o serviço passou a usar a contagem feita dentro da transação.

**Atualização do ADR-0003:** a consequência negativa "políticas avaliadas antes da transação" registrada no [ADR-0003](0003-servico-reservas-e-state.md) foi resolvida por esta decisão.

## Implementação e evidências

**Pull Requests:** #23 (estratégias concretas) e #29 (integração ao serviço e transação). O #29 leva à `main` o conteúdo do #24, que foi integrado na branch do #23 depois que ela já tinha sido fundida.

**Diagrama de classes:** [Strategy — políticas de reserva](../diagrams/classes-strategy-politicas.md)

### Links permanentes

- [Estratégias concretas — `app/domain/politicas_reserva.py`, linhas 27-89](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/2114eaa66a41d055d8621cdf6029544355d3c59e/app/domain/politicas_reserva.py#L27-L89)
- [Serviço recebe as políticas pelo construtor — `app/application/servico_reservas.py`, linhas 44-58](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/be275504dd8cbacd19772a856d0a5b5c7f3a93ec/app/application/servico_reservas.py#L44-L58)
- [Serviço aplica as políticas sem conhecê-las — `app/application/servico_reservas.py`, linhas 172-185](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/be275504dd8cbacd19772a856d0a5b5c7f3a93ec/app/application/servico_reservas.py#L172-L185)
- [Políticas avaliadas dentro da transação — `repositorio_reservas_sqlite.py`, linhas 54-82](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/be275504dd8cbacd19772a856d0a5b5c7f3a93ec/app/infrastructure/repositorios/repositorio_reservas_sqlite.py#L54-L82)
- [Composição das políticas padrão — `app/api/dependencies.py`, linhas 57-79](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/be275504dd8cbacd19772a856d0a5b5c7f3a93ec/app/api/dependencies.py#L57-L79)
- [Troca de estratégia no serviço — `tests/test_integracao_politicas.py`, linhas 108-127](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/be275504dd8cbacd19772a856d0a5b5c7f3a93ec/tests/test_integracao_politicas.py#L108-L127)
- [Limite respeitado com 8 pedidos simultâneos — `tests/test_integracao_politicas.py`, linhas 161-196](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/be275504dd8cbacd19772a856d0a5b5c7f3a93ec/tests/test_integracao_politicas.py#L161-L196)
