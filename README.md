# CineReserve - Movie Ticket Reservation System

## Project Information

- Course: CMPE341 - Database Design and Management
- Section: 3
- Group: 6

## Technologies

- PostgreSQL 16
- Python 3.12
- Flask
- HTML and CSS
- Docker and Docker Compose
- Gunicorn

## Installation and Execution

Requirements: Git, Docker and Docker Compose.

```bash
git clone https://github.com/ranapehlivan/movie-ticket-reservation-section3-group6.git
cd movie-ticket-reservation-section3-group6
docker compose up --build
```

Open the application in your browser:

http://localhost:8000

The database tables and sample records are initialized automatically on the first startup.

## Demo Accounts

| Role | Email | Password |
| --- | --- | --- |
| Administrator | rana@example.com | Cinema123! |
| Customer | ceyda@example.com | Cinema123! |

These accounts are provided for academic demonstration only.

## Customer Features

- User registration and authentication
- Movie search and filtering
- Movie details and showtime selection
- Visual seat selection
- Ticket reservation and cancellation
- Simulated payment
- Active and past ticket records

## Administrator Features

- Movie insertion, updating and deletion
- Showtime management
- Hall capacity management
- Sales and revenue reports
- Hall occupancy reports

## Database

The database contains seven relational tables:

- customer
- movie
- hall
- seat
- showtime
- ticket
- payment

## Security and Data Integrity

- Hashed user passwords
- Role-based access control
- Parameterized SQL queries
- CSRF protection
- Primary and foreign key constraints
- Double booking prevention
- Transaction-based ticket and payment operations

## Limitations

- Payments are simulated.
- Hall capacity and registered seat records are managed separately.
- Movies and showtimes with dependent records cannot be deleted directly.
- Demo credentials are not intended for production use.

## Deployment

Cloud deployment information will be added after server configuration.

## Stop the Application

```bash
docker compose down
```

This project was developed for educational purposes.
