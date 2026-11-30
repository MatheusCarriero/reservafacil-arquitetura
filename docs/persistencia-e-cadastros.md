# Persistência e cadastros — contribuição do Integrante 2

## Escopo implementado

Esta contribuição adiciona persistência SQLite e endpoints de cadastro e consulta de usuários e salas. Também prepara a tabela de reservas com chaves estrangeiras para os próximos módulos.

## Banco de dados

O esquema é centralizado em `app/infrastructure/database.py`. A inicialização cria as tabelas caso ainda não existam. As chaves estrangeiras são ativadas em cada conexão.

| Tabela | Campos | Restrições principais |
|---|---|---|
| `usuarios` | `id`, `nome`, `email` | Nome e e-mail obrigatórios; e-mail único sem diferenciar maiúsculas/minúsculas |
| `salas` | `id`, `nome`, `capacidade`, `ativa` | Nome obrigatório; capacidade maior que zero |
| `reservas` | `id`, `usuario_id`, `sala_id`, `inicio`, `fim`, `status` | Referências a usuário e sala; início anterior ao fim |

## Repositórios

`RepositorioUsuariosSQLite` implementa criação, busca por identificador, busca por e-mail e listagem. `RepositorioSalasSQLite` implementa criação, busca por identificador e listagem com opção de filtrar salas ativas.

As consultas usam parâmetros SQL (`?`) em vez de concatenar valores recebidos, evitando que dados de entrada sejam interpretados como parte do comando SQL. Exemplo de `RepositorioUsuariosSQLite.criar`:

```python
connection.execute(
    "INSERT INTO usuarios (nome, email) VALUES (?, ?)",
    (nome, email),
)
```

O contrato fica no domínio, sem importar SQLite:

```python
class RepositorioUsuarios(Protocol):
    def criar(self, nome: str, email: str) -> Usuario: ...
    def obter(self, usuario_id: int) -> Usuario | None: ...
```

A implementação concreta fica em Infrastructure e é fornecida à API por injeção de dependência.

## Endpoints

| Método | Rota | Resultado |
|---|---|---|
| POST | `/usuarios` | Cadastra usuário |
| GET | `/usuarios` | Lista usuários |
| GET | `/usuarios/{usuario_id}` | Consulta usuário |
| POST | `/salas` | Cadastra sala |
| GET | `/salas` | Lista salas |
| GET | `/salas/{sala_id}` | Consulta sala |
| GET | `/salas?apenas_ativas=true` | Lista somente salas ativas |

A documentação interativa fica em `/docs`.

## SOLID e Clean Code observáveis

- **DIP:** os contratos de repositório permanecem em `app/domain/contratos.py`; as implementações SQLite ficam em Infrastructure. As rotas recebem repositórios por injeção de dependência.
- **SRP:** `Database` cuida de conexão e esquema; cada repositório cuida de uma entidade; cada módulo de API expõe as rotas de um recurso.
- **OCP:** uma nova implementação de persistência pode implementar os Protocols sem alterar os modelos de domínio.
- **Nomes explícitos:** métodos como `obter_por_email`, `listar` e `inicializar` descrevem suas operações.
- **Tratamento explícito:** e-mail duplicado é convertido em HTTP 409; registro inexistente em HTTP 404; entrada inválida em HTTP 400 ou 422.
- **Segurança das consultas:** valores são passados como parâmetros SQL.

## Testes

Execute `python -m pytest -q`. Os testes cobrem criação, consulta, listagem, normalização de e-mail, duplicidade, capacidade inválida e endpoints HTTP. Os bancos de teste são criados em diretórios temporários e não reutilizam o banco local.

## Como executar

Configure o ambiente e instale `requirements.txt`. Depois execute:

```bash
python -m uvicorn app.main:app --reload
```

Para usar outro arquivo SQLite, defina a variável de ambiente `RESERVAFACIL_DATABASE`. O padrão é `data/reservafacil.db`, ignorado pelo Git.
