# FoodGo Project

FoodGo is a data-intensive food-delivery prototype. Its backend demonstrates
regional data partitioning, database replication, caching, and event streaming
across separate SQL and NoSQL services.

## Prototype video

**YouTube demo:** [Add the YouTube video link here](PASTE_YOUTUBE_LINK_HERE)


## Architecture

The root `docker-compose.yml` includes the database, backend, and frontend
Compose files and starts the complete local prototype:

| Component | Purpose |
| --- | --- |
| FastAPI | REST API for restaurants, menus, orders, drivers, and admin summaries |
| PostgreSQL 17 | Users, customers, drivers, orders, order items, and payments |
| PostgreSQL standby | Streaming read replica for read-scaled queries |
| MongoDB replica set | Restaurant documents, nested menus and reviews, and driver location history |
| Redis | Menu/region cache, shopping carts, sessions, and distributed locks |
| Apache Kafka | Partitioned driver-location and order-status event topics |
| Nginx | Serves the prototype frontend on port `8080` |

Orders and order items are list-partitioned in PostgreSQL by
`restaurant_region_id` (`FI-LPR`, `FI-HEL`, and `FI-LAH`). Restaurant documents
are queried by `RegionID` in MongoDB. PostgreSQL writes go to the primary and
read-scaled queries use its standby; MongoDB writes go to the primary and
read-scaled restaurant queries use its secondary. Kafka topics use driver or
order IDs as their partition keys.

## Mock data

On a fresh start, the PostgreSQL initialization scripts generate:

- 120 demo customers and 10 demo drivers
- 300 regional orders, 600 order items, and 300 payments

The NoSQL fixture contains:

- 3 regions and 15 restaurants, with 103 menu items and 37 reviews
- 50 driver-location history records
- 10 shopping carts and 10 session tokens in Redis
- 30 GPS events and 15 order-status events for Kafka

## Run locally

Prerequisites: Docker Desktop (or Docker Engine) with Docker Compose V2.

From the repository root:

```bash
docker compose up -d --build
docker compose ps
```

The included `.env.example` documents the environment variables and demo
defaults. Copy it to `.env` only if you want to customize those values; the
stack starts without it. These credentials and the demo data are for local
prototyping only, not production use.

Useful URLs:

- Frontend: <http://localhost:8080>
- API documentation (Swagger UI): <http://localhost:8000/docs>
- API health response: <http://localhost:8000/>
- Restaurant list for Lappeenranta: <http://localhost:8000/restaurants/FI-LPR>

To follow backend startup and database initialization:

```bash
docker compose logs -f backend
```

Stop the containers while keeping database volumes:

```bash
docker compose down
```

To remove the volumes and all persisted local data as well:

```bash
docker compose down -v
```

### Data initialization behavior

PostgreSQL's initialization scripts and SQL seed data run when its data volume
is first created. The backend currently drops and reinitializes the MongoDB
database whenever it starts, so restaurant/menu changes made during a session
will be lost if the backend is restarted. Redis and Kafka are also initialized
with the fixture data at backend startup.

## Example user scenarios

Use the interactive API docs at `/docs` to try these flows.

### 1. Browse restaurants and update a menu

1. Request `GET /restaurants/FI-LPR` to browse restaurants in Lappeenranta.
2. Request `GET /restaurants/REST-101/menu?region_id=FI-LPR` to view Bella
   Italia's menu.
3. Add an item with `POST /restaurants/REST-101/menu?region_id=FI-LPR`, or
   update an existing item with
   `PATCH /restaurants/REST-101/menu/ITEM-1001?region_id=FI-LPR`.
   Updates require the current restaurant `version`; a stale version is
   rejected with a conflict response.

### 2. Create and progress an order

1. Create an order with `POST /orders`. For example:

   ```json
   {
     "customer_id": 1,
     "restaurant_id": "REST-101",
     "restaurant_region_id": "FI-LPR",
     "delivery_address": "Lappeenranta, Finland",
     "payment_method": "CARD",
     "items": [
       {
         "menu_item_id": "ITEM-1001",
         "amount": 1,
         "unit_price": 8.5
       }
     ]
   }
   ```

   Use a customer ID present in PostgreSQL. The API validates the restaurant
   and menu item against MongoDB and stores the order, line item, and pending
   payment together in PostgreSQL.
2. Progress the order with
   `PATCH /orders/{order_id}/status?region_id=FI-LPR`, using a body such as
   `{"status":"ACCEPTED"}`. This updates PostgreSQL and publishes an order
   status event to Kafka.
3. Read assigned work through
   `GET /drivers/{driver_id}/orders?region_id=FI-LPR`.

## API capabilities

Implemented flows include restaurant/menu reads and writes, order creation and
status updates, driver order lookup, admin statistics/order queries, and
database health checks. The menu update flow uses optimistic concurrency;
order status changes use a Redis distributed lock.