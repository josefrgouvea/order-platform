# Plataforma de Pedidos Orientada a Eventos

Uma plataforma de pedidos de uma loja online fictícia, construída em Python para
aprender, na prática, como funciona um backend moderno: API REST, autenticação,
banco NoSQL (DynamoDB), mensageria com Kafka, workers e testes automatizados.

Um cliente se cadastra e cria um pedido pela API. O pedido é salvo no DynamoDB
com status "PENDING", e um evento é publicado no Kafka. Um worker lê esse evento,
simula o pagamento e atualiza o pedido para "PAID" ou "PAYMENT_FAILED".

## Arquitetura

```mermaid
flowchart LR
    cliente[Cliente] -->|HTTP + JWT| api[orders-api]
    api -->|grava e lê| ddb[(DynamoDB)]
    api -->|user.created<br/>order.created| kafka{{Kafka}}
    kafka -->|order.created| worker[order-worker]
    worker -->|atualiza o status| ddb
    worker -->|order.paid<br/>order.payment_failed| kafka
```

| Serviço | Papel |
|---|---|
| **orders-api** | API REST em FastAPI. Cadastro, login com JWT e pedidos. Grava no DynamoDB e publica os eventos no Kafka. |
| **order-worker** | Consome os pedidos criados, simula o pagamento (recusado acima de R$ 5.000,00), atualiza o status e publica o resultado. |

Os serviços não se chamam diretamente: eles se comunicam por **eventos**. A API
responde na hora, e se o worker estiver fora do ar, os eventos esperam no tópico
e são processados quando ele voltar.

## Tecnologias

- **Python 3.13**, com **uv** (projeto e dependências) e **Ruff** (lint e formatação)
- **FastAPI** e **Pydantic** (API, validação e documentação Swagger)
- **DynamoDB** (DynamoDB Local no Docker) com **boto3**
- **Apache Kafka** (modo KRaft) com **confluent-kafka**, e **Kafka UI**
- **JSON Schema** para os contratos dos eventos
- **JWT** (PyJWT) e **Argon2** (pwdlib) para autenticação
- **Docker** e **Docker Compose**
- **pytest**, com **moto** para simular a AWS nos testes

## Como rodar

Pré-requisito: [Docker](https://www.docker.com/) instalado.

```bash
git clone https://github.com/josefrgouvea/order-platform.git
cd order-platform

# A chave que assina os tokens JWT (nunca vai para o git)
cp .env.example .env
# Troque o valor de JWT_SECRET_KEY no .env por uma chave gerada com:
python3 -c "import secrets; print(secrets.token_urlsafe(32))"

docker compose up --build
```

O Compose sobe tudo: a API, o worker, o DynamoDB, o Kafka e o Kafka UI, e cria
as tabelas e os tópicos automaticamente.

| O quê | Onde |
|---|---|
| Documentação da API (Swagger) | http://localhost:8000/docs |
| Kafka UI (tópicos e mensagens) | http://localhost:8080 |

### Testando o fluxo completo

1. No Swagger, cadastre um usuário em `POST /v1/users`.
2. Clique em **Authorize** e entre com o e-mail e a senha.
3. Crie um pedido em `POST /v1/orders`. Ele nasce `PENDING`.
4. Consulte o pedido em `GET /v1/orders/{order_id}`: em poucos segundos, ele
   passa a `PAID` (ou a `PAYMENT_FAILED`, se o total passar de R$ 5.000,00).
5. No Kafka UI, veja os eventos `order.created` e `order.paid` no tópico
   `orders.events`.

## Endpoints

| Endpoint | Acesso | Descrição |
|---|---|---|
| `POST /v1/users` | Público | Cadastra um usuário |
| `POST /v1/auth/login` | Público | Devolve um token JWT |
| `GET /v1/users/{id}` | 🔒 Token | Dados do próprio usuário |
| `GET /v1/users/{id}/orders` | 🔒 Token | Pedidos do próprio usuário, mais recentes primeiro |
| `POST /v1/orders` | 🔒 Token | Cria um pedido para o usuário do token |
| `GET /v1/orders/{id}` | 🔒 Token | Consulta um pedido do próprio usuário |
| `GET /health` | Público | Indica se a API está funcionando |

## Testes

Cada serviço tem os próprios testes, que **não precisam do Docker**:

```bash
cd services/orders-api
uv sync
uv run pytest

cd ../order-worker
uv sync
uv run pytest
```

São mais de 70 testes na API: regras de negócio, validação, rotas,
autenticação, autorização, eventos publicados e os repositórios do DynamoDB
(com o moto simulando a AWS).

## Decisões técnicas

- **Camadas (rota, serviço, repositório) com injeção de dependência.** Trocar o
  armazenamento em memória pelo DynamoDB mudou um único arquivo.
- **Modelagem do DynamoDB a partir das consultas.** Dois índices secundários: um
  para buscar usuários por e-mail, outro para listar os pedidos de um usuário já
  ordenados por data. Nenhuma consulta usa `Scan`.
- **Segurança:** senhas guardadas só como hash Argon2; tokens JWT com expiração;
  cada usuário acessa apenas os próprios dados; o login responde 
  igual para e-mail inexistente e senha errada; o dono do pedido vem do token.
- **Contratos dos eventos em JSON Schema**, validados antes de cada publicação.
- **Eventos com chave `order_id`**, para que todos os eventos de um mesmo pedido
  caiam na mesma partição e fiquem em ordem.
- **Commit do offset só depois do processamento** no worker (entrega "pelo menos
  uma vez"): nenhum evento se perde se o worker cair.

## Status

| Fase | Conteúdo | Status |
|---|---|---|
| 0 | Fundação: uv, Ruff, FastAPI | ✅ |
| 1 | API REST, camadas, erros padronizados e testes | ✅ |
| 2 | Docker, DynamoDB, senha com hash e JWT | ✅ |
| 3 | Kafka, contratos dos eventos e order-worker | 🚧 em andamento |
| 4 | Observabilidade: logs estruturados, Prometheus, Grafana e Jaeger | ⏳ |
| 5 | notification-worker e CI com GitHub Actions | ⏳ |

### Próximos passos e limitações conhecidas

- **Worker resistente a mensagens inválidas**, sem cair por causa de um evento
  malformado.
- **Escrita dupla:** a API grava no banco e depois publica no Kafka. Se ela cair
  entre as duas operações, o evento se perde. A solução planejada é o padrão
  *Transactional Outbox*.
- **Idempotência no worker**, para que um evento entregue duas vezes não seja
  processado duas vezes.