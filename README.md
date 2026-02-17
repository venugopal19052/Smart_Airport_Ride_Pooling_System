# Smart Airport Ride Pooling System

A Django-based backend system for grouping passengers into shared cabs with optimized routing and dynamic pricing.

## Tech Stack
- **Language**: Python 3.x
- **Framework**: Django 5.x, Django REST Framework
- **Database**: SQLite (default), extensible to PostgreSQL.

## Setup Instructions

1. **Clone & Install Dependencies**
   ```bash
   pip install django djangorestframework
   ```

2. **Database Setup**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

3. **Run Server**
   ```bash
   python manage.py runserver
   ```

4. **Run Tests**
   ```bash
   python manage.py test Ride_Pooling_System
   ```

## API Documentation

### 1. Request a Ride
- **Endpoint**: `POST /api/request-ride/`
- **Body**:
  ```json
  {
      "source": "Airport",
      "destination": "Downtown",
      "source_lat": 12.9716,
      "source_lng": 77.5946,
      "dest_lat": 13.0000,
      "dest_lng": 77.6000,
      "luggage_count": 1
  }
  ```
- **Response**: Returns created ride details including `id`, `status` (MATCHED/PENDING), and `fare`.

### 2. Check Ride Status
- **Endpoint**: `GET /api/ride-status/{id}/`

### 3. Cancel Ride
- **Endpoint**: `POST /api/cancel-ride/{id}/`

## Key Features & Assumptions
- **Greedy Matching**: Rides are matched immediately upon creation based on destination proximity (5km radius) and cab capacity.
- **Dynamic Pricing**: Fare = Base (50) + Distance * 10 * Surge Multiplier. Surge is based on active request/cab ratio.
- **Concurrency**: Handled via atomic transactions (conceptual in this basic version) and stateless API design.
- **Geo-Location**: Uses Haversine formula for distance calculation.

## Architecture & Design
See `DESIGN.md` for detailed architecture, class diagrams, and complexity analysis.
