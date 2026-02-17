# Design Document - Smart Airport Ride Pooling System

## 1. High Level Architecture
The system follows a typical 3-tier architecture:
- **Presentation Layer**: Django REST Framework API endpoints.
- **Application Layer**: Business logic (Matching Service, Pricing Service) in `services.py`.
- **Data Layer**: SQLite Database (can be swapped for PostgreSQL).

## 2. Low Level Design (Class Diagram)
Key classes involved:
- **RideRequest**: Stores user request details.
- **Cab**: Represents a vehicle.
- **CabGroup**: Represents a matched group.

Relationship:
- `Cab` 1 -- * `CabGroup` (One cab can have multiple historical groups, but only 1 active)
- `CabGroup` * -- * `RideRequest` (A group has many passengers)

## 3. Concurrency Strategy
- **Database Locks**: Django's `select_for_update` (not implemented in basic version but recommended for production) or optimistic locking.
- **Atomic Transactions**: Critical operations like matching a ride should be wrapped in `transaction.atomic()`.
- **Worker Queues**: In a production setup, matching would be offloaded to Celery workers to handle high throughput (100 RPS) without blocking the request thread.

## 4. DSA Approach & Complexity
### Algorithm: Greedy Geo-Spatial Matching
1. **Goal**: Minimize wait time and detour.
2. **Approach**:
   - When a request comes in, search for active `COLLECTING` groups.
   - Filter groups by capacity.
   - Filter groups by destination proximity (e.g., within 5km radius).
   - If match found -> Add to group.
   - Else -> Create new group with available cab.
3. **Complexity**:
   - **Time**: O(G * R) where G is number of active groups and R is active requests per group. Optimizable to O(1) or O(log N) with Geo-Spatial Indexing (e.g., PostGIS, QuadTrees).
   - **Space**: O(N) where N is number of active users.

## 5. Database Schema & Indexing
### Schema
- `User`: Standard Django User.
- `Cab`: `id, driver_name, license_number, capacity, status`.
- `RideRequest`: `id, passenger_id, source, destination, lat/long, status`.
- `CabGroup`: `id, cab_id, status`.

### Indexing Strategy
- **RideRequest**: Index on `status` (frequent filtering for PENDING).
- **Cab**: Index on `status` (frequent filtering for AVAILABLE).
- **Lat/Long**: Spatial index (GiST in Postgres) for efficient distance queries.
