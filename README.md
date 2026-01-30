# Classy-py

Classy-py is the backend service for **Classy**, a retro-inspired image processing and journaling application. Built with FastAPI and SQLAlchemy, it provides a robust API for uploading images, applying high-quality "retro camera" filters, and analyzing your photography habits with location-based statistics.

## ✨ Features

- **Retro Image Processing**: Automatically applies a "Huji Cam" style filter to uploaded images, including:
  - Chromatic Aberration (3D color fringing)
  - Random Light Leaks (vintage edge burns)
  - Subtle Vignette
  - Iconic Digital Timestamp (extracted from EXIF data)
- **Image Management**: Complete API for uploading, listing, streaming, and deleting your processed photos.
- **Intelligent Statistics**: 
  - Tracks total images and unique locations visited.
  - Reverse geocoding (via OpenCage) to identify countries and cities.
  - Calculates "Most Frequent City" and "Average Images per City".
- **Secure Authentication**: Integrated with Firebase Admin SDK for robust user management and authentication.
- **Async Architecture**: Fully asynchronous database operations using `SQLAlchemy` and `asyncpg`.

## 🛠 Tech Stack

- **Framework**: [FastAPI](https://fastapi.tiangolo.com/)
- **Database**: [PostgreSQL](https://www.postgresql.org/) with [SQLAlchemy](https://www.sqlalchemy.org/) (Async)
- **Image Processing**: [Pillow (PIL)](https://python-pillow.org/)
- **Geocoding**: [OpenCage Geocoding API](https://opencagedata.com/)
- **Auth**: [Firebase Admin SDK](https://firebase.google.com/docs/admin/setup)
- **Deployment**: [Docker](https://www.docker.com/) & [Nginx](https://www.nginx.com/)

## 🚀 Getting Started

### Prerequisites

- Python 3.13+ (or Docker)
- [OpenCage API Key](https://opencagedata.com/api)
- Firebase Project & Service Account Key (`firebase-credentials.json`)

### Configuration

Create a `.env` file in the root directory based on `.env.example`:

```env
DATABASE_URL=postgresql+asyncpg://postgres:password@db:5432/classy_db
FIREBASE_CREDENTIALS_PATH=firebase-credentials.json
OPENCAGE_API_KEY=your_api_key_here
```

Ensure your `firebase-credentials.json` is placed in the project root (or the path specified in `.env`).

### Running with Docker (Recommended)

The easiest way to run the entire stack (API, Database, Nginx) is using Docker Compose:

```bash
docker-compose up --build
```

The API will be available at `http://localhost`.

### Running Locally (Development)

1.  **Install dependencies** (using [uv](https://github.com/astral-sh/uv) recommended):
    ```bash
    uv sync
    ```
2.  **Start the Database**: Ensure a PostgreSQL instance is running and matches your `DATABASE_URL`.
3.  **Run the application**:
    ```bash
    uv run uvicorn app.main:app --reload
    ```

## 📍 API Endpoints

### Images
- `POST /images/`: Upload a new image (multipart/form-data).
- `GET /images/`: List all images for the authenticated user.
- `GET /images/{image_id}`: Stream the raw processed image data.
- `DELETE /images/{image_id}`: Delete an image.

### Statistics
- `GET /stats/`: Retrieve location-based statistics and activity summaries.

## 📂 Project Structure

```text
├── app/
│   ├── routers/           # API route definitions (images, stats)
│   ├── models.py          # SQLAlchemy database models
│   ├── schemas.py         # Pydantic models for validation
│   ├── image_processing.py # Retro filter logic (Pillow)
│   ├── auth.py            # Firebase authentication middleware
│   ├── database.py        # DB connection and session management
│   └── main.py            # FastAPI application entry point
├── docker-compose.yml     # Multi-container orchestration
├── nginx.conf             # Reverse proxy configuration
└── pyproject.toml         # Project dependencies and metadata
```

## 📜 License

This project is licensed under the MIT License.
