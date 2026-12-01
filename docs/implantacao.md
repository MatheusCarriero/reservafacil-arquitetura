# Implantação e demonstração local — ReservaFácil

## Ambiente e finalidade

O ReservaFácil é uma API acadêmica executada localmente em **Python 3.13**, **FastAPI** e **SQLite**. Não requer servidor de banco externo, filas ou frontend. Este guia demonstra a execução e as limitações; **não é um manual de produção**.

## Pré-requisitos

- Python 3.13 e Git.
- Acesso ao terminal Windows PowerShell (comandos abaixo) ou um terminal equivalente.
- Acesso à internet apenas para instalar as dependências na primeira execução.

## Instalar em Windows PowerShell

```powershell
git clone https://github.com/MatheusCarriero/reservafacil-arquitetura.git
cd reservafacil-arquitetura
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Se o projeto já estiver clonado, entre na pasta do repositório e ative `.venv`, sem cloná-lo de novo. No Linux/macOS, a ativação é `source .venv/bin/activate`.

## Banco de dados

Na primeira inicialização, a aplicação cria as tabelas de usuários, salas e reservas. O arquivo padrão é `data/reservafacil.db`, ignorado pelo Git. Para configurar outro caminho **antes de iniciar** a API:

```powershell
$env:RESERVAFACIL_DATABASE = "data/reservafacil.db"
```

O SQLite é persistente em disco, mas as notificações do Observer **não são persistidas**. Alterar o caminho do banco cria uma base independente. Evite apagar o arquivo `.db` se quiser conservar seus dados.

## Iniciar a API

```powershell
python -m uvicorn app.main:app --reload
```

- API / Swagger: http://127.0.0.1:8000/docs
- Saúde: http://127.0.0.1:8000/health
- Detalhes de saúde: http://127.0.0.1:8000/health/detalhes

`GET /health/detalhes` relata status, horário UTC e tempo de atividade; **não verifica conexão com o banco**. O modo `--reload` é voltado ao desenvolvimento, não à produção.

## Demonstração funcional via PowerShell

Com a API em execução, abra **outro** terminal PowerShell:

```powershell
$base = "http://127.0.0.1:8000"
$identificador = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()

$usuario = Invoke-RestMethod -Uri "$base/usuarios" -Method Post `
  -ContentType "application/json" `
  -Body (@{ nome = "Pessoa Demonstração"; email = "demo$identificador@exemplo.com" } | ConvertTo-Json)

$sala = Invoke-RestMethod -Uri "$base/salas" -Method Post `
  -ContentType "application/json" `
  -Body (@{ nome = "Sala Demonstração"; capacidade = 8 } | ConvertTo-Json)

$inicio = (Get-Date).ToUniversalTime().AddDays(2)
$fim = $inicio.AddHours(1)
$reserva = Invoke-RestMethod -Uri "$base/reservas" -Method Post `
  -ContentType "application/json" `
  -Body (@{
    usuario_id = $usuario.id
    sala_id = $sala.id
    inicio = $inicio.ToString("o")
    fim = $fim.ToString("o")
  } | ConvertTo-Json)

$reserva
Invoke-RestMethod -Uri "$base/reservas/disponibilidade?sala_id=$($sala.id)&inicio=$([uri]::EscapeDataString($inicio.ToString('o')))&fim=$([uri]::EscapeDataString($fim.ToString('o')))"
Invoke-RestMethod -Uri "$base/reservas/$($reserva.id)/cancelamento" -Method Post
```

O teste demonstra cadastro, criação, disponibilidade e cancelamento. Na saída de log da API são emitidos eventos `reserva.criada` e `reserva.cancelada`; ambos também são entregues ao `ObservadorNotificacaoInterna` em memória, comprovado em `tests/test_integracao_notificacoes.py`. **Não existe endpoint público para consultar notificações, nem envio de e-mail.**

### Regras de reserva

- Data/hora com fuso horário e início futuro.
- Duração máxima de **4 horas**.
- Máximo de **3 reservas ativas** por usuário.
- Antecedência máxima de **90 dias**.
- A mesma sala não pode ter reservas em horários sobrepostos.
- `422` indica validação de período ou política; `409` indica conflito de horário ou transição; `404` indica recurso inexistente.

O controle de concorrência usa `BEGIN IMMEDIATE` no SQLite para verificar limites e conflitos dentro da mesma transação.

## Qualidade e integração contínua

```powershell
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
```

Os mesmos comandos são executados por `.github/workflows/ci.yml` em PRs e pushes para `main`. Os testes empregam bases temporárias, não o banco real de demonstração.

## Limitações e riscos assumidos

- Sem autenticação/autorização, TLS próprio, gestão de usuários corporativa ou frontend.
- Banco SQLite local, apropriado ao escopo acadêmico; não foi validada escalabilidade em produção.
- Notificações internas são armazenadas somente na memória do processo e perdidas na reinicialização; o histórico não é entregue a clientes HTTP.
- O publicador Observer é síncrono, e seus consumidores podem aumentar a duração da requisição.
- Não foram executados benchmarks, testes de carga ou ensaios de disponibilidade contínua.
- Não há evidência de backup automatizado, monitoramento externo ou implantação em servidor de produção.

Para decisões e alternativas, consulte os ADRs em `adrs/`, os diagramas em `diagrams/` e a matriz em `docs/matriz-requisitos.md`.
