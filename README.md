# FoodGo Project

FoodGo is a data-intensive food-delivery prototype. Its backend demonstrates
regional data partitioning, database replication, caching, and event streaming
across separate SQL and NoSQL services.

Its frontend provides a user-friendly platform for customers, restaurants,
delivery drivers, and administrators, connecting the different database
services through the REST API.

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
| HTML, CSS and JavaScript | User interfaces and communication with the backend |
| Google Maps | Delivery route visualization and navigation |

Orders and order items are list-partitioned in PostgreSQL by
`restaurant_region_id` (`FI-LPR`, `FI-HEL`, and `FI-LAH`). Restaurant documents
are queried by `RegionID` in MongoDB. PostgreSQL writes go to the primary and
read-scaled queries use its standby; MongoDB writes go to the primary and
read-scaled restaurant queries use its secondary. Kafka topics use driver or
order IDs as their partition keys.

## Mock data

On a fresh start, the PostgreSQL initialization scripts generate:

- 120 demo customers and 10 demo drivers
- 5 demo restaurant accounts and 2 demo administrator accounts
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

## Demo accounts

FoodGo provides four different user roles. Each role has
its own interface and functionalities.

| Role | Email |
| --- | --- |
| Customer | customer1@foodgo.test |
| Restaurant (Bella Italia, REST-101) | restaurant1@foodgo.test |
| Driver | driver4@foodgo.test |
| Administrator | admin1@foodgo.test |

Password for all demo accounts:

`DEMO_ONLY_NOT_A_PASSWORD_HASH`

These accounts are intended for local demonstration purposes only.

After logging in, users are automatically redirected to the interface
corresponding to their role.

If an existing PostgreSQL volume is reused from a previous version,
the new demo accounts and updated seed data may not be present.

## Frontend and user interfaces

The frontend was developed using HTML, CSS and JavaScript.
It communicates with the FastAPI backend through REST API endpoints.

The visual design follows the interface mockups created during the first
part of the project, maintaining a consistent visual identity across all
user interfaces.

### Login interface

The login interface allows registered users to access the platform
using their email and password. Depending on their role, users are
redirected to the corresponding interface.

### Customer interface

The customer interface allows users to browse available restaurants
and interact with the food delivery platform.

Main functionalities:

- Browse restaurants and their menus.
- View restaurant information and product details.
- Add products to the shopping cart.
- Modify product quantities or remove products.
- View the total price of an order.
- Enter a delivery address.
- Complete the checkout process.
- Consult order history and order status.

### Restaurant interface

The restaurant interface is designed to manage incoming orders
and restaurant menus.

Its main functionalities include:

- View incoming orders.
- Accept or reject orders.
- Update the preparation status of orders.
- Organize orders according to their current status.
- Browse the restaurant menu.
- Add, edit and delete menu products.
- Use integrated forms and confirmation dialogs.

Changes to restaurant menus are communicated to the backend,
which manages the corresponding MongoDB documents.

### Driver interface

The driver interface allows delivery drivers to manage their
assigned orders and delivery routes.

Main functionalities:

- View assigned delivery orders.
- Consult order details and products.
- Display restaurant information.
- View pickup and delivery addresses.
- Display delivery routes through an integrated Google Maps view.
- Open Google Maps for navigation.
- Update order collection and delivery status.
- Confirm delivery actions through integrated dialogs.

### Administrator interface

The administrator interface provides an overview of the platform
and its database services.

Main functionalities:

- View the total number of customers, restaurants, drivers and orders.
- Consult registered users and their roles.
- Browse restaurants across different regions.
- Consult drivers and their availability.
- View orders, customers, restaurants, assigned drivers and prices.
- Monitor the connection status of the different database services.

The database monitoring section displays:

- PostgreSQL Primary
- PostgreSQL Standby Replica
- MongoDB Primary
- MongoDB Secondary
- Redis Cache
- Apache Kafka

This interface combines information retrieved from the different
database systems through the backend.

## Frontend example scenarios

### 1. Customer creates an order

1. Log in using a customer account.
2. Select a restaurant and browse its menu.
3. Add products to the shopping cart.
4. Review the cart and enter a delivery address.
5. Complete the checkout process.
6. Consult the order in the My Orders section.

### 2. Restaurant manages orders and products

1. Log in using a restaurant account.
2. Consult incoming orders.
3. Accept an order and update its preparation status.
4. Open the Menu section.
5. Add, edit or delete a product using the integrated forms.

### 3. Driver completes a delivery

1. Log in using a driver account.
2. Select an assigned order.
3. Open the order details.
4. View the pickup and delivery addresses.
5. Consult the route through Google Maps.
6. Confirm the collection or delivery of the order.

### 4. Administrator monitors the platform

1. Log in using an administrator account.
2. Consult the platform statistics.
3. Browse users, restaurants, drivers and orders.
4. Open the Databases section to monitor the database services.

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

