# Barber Studio

[![Tests](https://github.com/DjPeev/Barber/actions/workflows/tests.yml/badge.svg)](https://github.com/DjPeev/Barber/actions/workflows/tests.yml)

An online booking site for a barber shop, built with Django and PostgreSQL.

![Home page](docs/home.png)

## Status

Work in progress. Visitors can pick a service, a barber, a day and see the free times.
Saving the booking, email and SMS confirmations, user accounts and the Bulgarian/English
switch are next. See the [roadmap](TODO.md) (in Bulgarian).

## Highlights

- **No double bookings:** a PostgreSQL exclusion constraint rejects overlapping
  appointments, even if two clients book at the same moment.
- **Free slots** are calculated from working hours, existing bookings and the current time.
- **Tested** with Django's test runner on every push through GitHub Actions.
- Services, barbers and working hours are managed in the Django admin.

## Tech stack

Python 3.13, Django 5.2, PostgreSQL 18, Docker Compose

## Run it locally

You need Docker.

```bash
git clone https://github.com/DjPeev/Barber.git
cd Barber
cp .env.example .env
docker compose up -d --build
docker compose exec web python manage.py migrate
docker compose exec web python manage.py seed
docker compose exec web python manage.py createsuperuser
```

Open http://localhost:8000.

## Tests

```bash
docker compose exec web python manage.py test
```
