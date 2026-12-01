# Revisão final e rastreabilidade acadêmica — ReservaFácil

**Base de revisão:** código integrado à `main` até o ADR-0005 e SOLID, complementado por esta proposta de Observer, implantação e atualização dos diagramas. A aprovação definitiva da CI depende de executar o workflow do PR que receber a proposta.

## Evidências principais

| Requisito | Evidência no repositório | Avaliação |
|---|---|---|
| Monolito modular | `app/api/`, `app/application/`, `app/domain/`, `app/infrastructure/`; [ADR-0001](../adrs/0001-estrutura-geral.md) | Implementado |
| 5 decisões arquiteturais | [ADRs 0001–0005](../adrs/) | Documentados com decisões, alternativas e consequências |
| C4 — contexto, contêineres, componentes | [Diagramas C4](../diagrams/) | Documentados; componentes atualizados nesta revisão |
| Diagrama de sequência | [Fluxos de reservas](../diagrams/sequencia-reservas.md) | Documentado |
| GoF State | [State](../app/domain/estados_reserva.py), [diagrama](../diagrams/classes-state-reserva.md) | Implementado |
| GoF Strategy | [Políticas](../app/domain/politicas_reserva.py), [diagrama](../diagrams/classes-strategy-politicas.md) | Implementado |
| GoF Observer | [Publicador](../app/infrastructure/publicador_eventos.py), [diagrama](../diagrams/classes-observer-reservas.md) | Implementado; teste da API nesta proposta |
| Cinco princípios SOLID | [Documento com evidências](4-solid.md) | Documentado, com limitações declaradas |
| Clean Code | [Evidências](clean-code.md) | Documentado |
| Qualidade ISO/IEC 25010:2023 | [Três atributos prioritários](atributos-qualidade.md) | Priorização acadêmica, não certificação |
| Padrão transversal | [Observabilidade](7-transversal.md) | Logging JSON e health detalhado |
| Automação de qualidade | [CI](../.github/workflows/ci.yml) | Pytest + Ruff em PR e push para `main` |
| Instalação e demonstração | [Guia de implantação](implantacao.md) | Documentado para execução local |
| Testes Observer via API | [Teste de criação e cancelamento](../tests/test_integracao_notificacoes.py) | Executar novamente no CI do PR |

## Limitações registradas (não ocultar na apresentação)

1. Não há autenticação, autorização ou interface gráfica; é um protótipo acadêmico.
2. Notificações e registro de observadores são mantidos **em memória**, não há envio de e-mail e não existe endpoint de consulta das mensagens.
3. Os testes funcionais não comprovam desempenho, escalabilidade ou disponibilidade em produção. Não foram apresentados benchmarks.
4. O health detalhado não verifica a disponibilidade do banco de dados.
5. A evidência de participação individual dos **cinco integrantes** deve ser confirmada no histórico real de issues, commits e revisões do GitHub; esta documentação não substitui essa conferência.
6. Configurações de proteção da branch `main` e revisão formal por colegas dependem de verificação de permissões/Settings e do histórico do GitHub.
7. Os diagramas Mermaid devem ser inspecionados visualmente na interface do GitHub e na apresentação.

## Checklist para a entrega

- [x] Cinco ADRs e três padrões GoF presentes no repositório.
- [x] Diagrama de classes para State, Strategy e Observer.
- [x] SOLID, Clean Code, qualidade e observabilidade documentados.
- [x] Guia de execução/demonstração local preparado.
- [ ] Confirmar GitHub Actions **verde no PR desta finalização e no merge em `main`**.
- [ ] Conferir renderização dos diagramas Mermaid no GitHub.
- [ ] Confirmar contribuições dos cinco participantes com evidências individuais reais.
- [ ] Registrar aprovação do grupo ou professor, se exigida no enunciado.

Este checklist diferencia artefatos técnicos presentes de verificações que exigem conferência externa ou humana. Não declarar certificação ISO, métricas de carga ou prontidão de produção.
