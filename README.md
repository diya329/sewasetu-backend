# 🚀 SewaSetu Backend

### Scalable Civic Complaint Management REST API

Built with **FastAPI**, **PostgreSQL**, **SQLAlchemy**, **JWT Authentication**, **Cloudinary**, and **Google Maps Platform**.

SewaSetu Backend is a RESTful API powering a civic complaint management platform. It provides secure authentication, complaint registration, cloud-based image storage, GPS-enabled location support, and scalable backend architecture following modern software engineering practices.

# System Architecture

                    +-----------------------+
                    |    Flutter Mobile     |
                    |      Application      |
                    +-----------+-----------+
                                |
                          HTTP Requests
                                |
                                ▼
                  +---------------------------+
                  |      FastAPI Backend      |
                  | Authentication • Business |
                  | Logic • Validation        |
                  +-----------+---------------+
                              |
        ┌─────────────────────┼─────────────────────┐
        │                     │                     │
        ▼                     ▼                     ▼
+---------------+     +----------------+    +------------------+
| PostgreSQL DB |     |   Cloudinary   |    | Google Maps API  |
| Complaint Data|     | Image Storage  |    | Location Services|
+---------------+     +----------------+    +------------------+


# Features

- Secure JWT Authentication
- User Registration & Login
- Complaint Registration & Management
- Image Upload with Cloudinary
- GPS Location Support
- Google Maps Integration
- PostgreSQL Database Integration
- RESTful API Architecture
- Request Validation using Pydantic
- Database Migrations with Alembic
- Modular Backend Architecture


# Tech Stack

| Category | Technology |
|----------|------------|
| Language | Python |
| Framework | FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Authentication | JWT |
| Validation | Pydantic |
| Image Storage | Cloudinary |
| Maps | Google Maps Platform |
| Database Migration | Alembic |
| API Documentation | Swagger UI / ReDoc |
| Version Control | Git & GitHub |


# Project Structure

sewasetu-backend/

├── app/
│   ├── config/
│   ├── dependencies/
│   ├── models/
│   ├── routers/
│   ├── schemas/
│   ├── services/
│   ├── utils/
│   └── main.py
│
├── alembic/
│   ├── versions/
│   ├── env.py
│   └── alembic.ini
│
├── tests/
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md


# Getting Started

## Clone the repository

```bash
git clone https://github.com/diya329/sewasetu-backend.git
```

## Navigate to the project

```bash
cd sewasetu-backend
```

## Create a virtual environment

```bash
python -m venv venv
```

## Activate the environment

### Windows

```bash
venv\Scripts\activate
```

### Linux / macOS

```bash
source venv/bin/activate
```

## Install dependencies

```bash
pip install -r requirements.txt
```

## Configure Environment Variables

Create a `.env` file using `.env.example` as reference.

## Run the development server

```bash
uvicorn app.main:app --reload
```


# Environment Variables

```env
DATABASE_URL=

SECRET_KEY=

ALGORITHM=HS256

ACCESS_TOKEN_EXPIRE_MINUTES=

CLOUDINARY_CLOUD_NAME=

CLOUDINARY_API_KEY=

CLOUDINARY_API_SECRET=

GOOGLE_MAPS_API_KEY=
```

---

# API Documentation

After starting the server:

### Swagger UI

```
http://127.0.0.1:8000/docs
```

### ReDoc

```
http://127.0.0.1:8000/redoc
```

---

# Professional Highlights

During the development of this project, the following backend engineering concepts were implemented:

- RESTful API Development using FastAPI
- Secure JWT-based Authentication
- Database Design with PostgreSQL
- ORM Implementation using SQLAlchemy
- Request Validation using Pydantic
- Database Version Control using Alembic
- Cloud Image Storage with Cloudinary
- Google Maps API Integration
- Modular Project Architecture
- Git & GitHub Version Control

---

# Future Enhancements

- Redis Caching
- Docker Containerization
- Role-Based Access Control (RBAC)
- Push Notifications
- AI-powered Complaint Classification
- Complaint Analytics Dashboard
- CI/CD Pipeline
- Production Deployment

---

# Project Status

This project is currently under active development, with additional features and architectural improvements planned for future releases.
