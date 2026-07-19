# Shopflow

Shopflow is a training e-commerce backend project.

Initial scope:
- Product catalog
- User authentication
- Orders and checkout
- Background jobs

## Local setup

Install dependencies:

```powershell
uv sync
```

Start the API, Postgres, and Redis:

```powershell
docker compose up --build
```

Open the API docs:

```text
http://127.0.0.1:8000/docs
```

Run tests:

```powershell
uv run pytest
```

## API

- `GET /health`
- `GET /products`
- `POST /products`
- `GET /products/{product_id}`
- `PATCH /products/{product_id}`
- `DELETE /products/{product_id}`
