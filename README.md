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
## Cloud Deployment

The application is deployed on a Microsoft Azure
virtual machine.

- Region: South Africa North
- Operating System: Ubuntu Server 24.04 LTS
- Virtual Machine Size: Standard B2ls_v2
- CPU: 2 vCPUs
- RAM: 4 GB
- Deployment: Docker Compose
- Application Port: 8000

### Live Application

http://102.37.106.146:8000

The application is available for academic demonstration
and testing purposes. Payments are simulated.
The deployment uses HTTP and is not intended for
production use.

## Stop the Application

```bash
docker compose down
```

This project was developed for educational purposes.
