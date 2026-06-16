# Facade Fast -- Building Facade Generation Service

> A CycleGAN-based service that converts semantic segmentation maps into building facade elevations.

![Python](https://img.shields.io/badge/Python-3.10-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green) ![PyTorch](https://img.shields.io/badge/PyTorch-2.12-red) ![Vue 3](https://img.shields.io/badge/Vue_3-3.5-brightgreen)

---

## Overview

Facade Fast is a deep learning-powered building facade generation service. Users upload a semantic segmentation map, and the system automatically generates the corresponding building facade (elevation) through a **CycleGAN / U-Net generator model**.

Use cases:

- Architectural design and visualization
- Urban style planning
- Academic research on facade generation and style transfer

### Sample

| Input (Segmentation Map) | Output (Generated Facade) |
| :---: | :---: |
| ![Input sample](backend/input.jpg) | ![Output sample](backend/output.png) |

---

## Tech Stack

| Layer | Technology | Description |
| :--- | :--- | :--- |
| **Backend** | FastAPI (Python 3.10) | High-performance async API framework |
| **Deep Learning** | PyTorch 2.12 (CPU) | CycleGAN U-Net generator inference |
| **Database** | PostgreSQL 15 | User authentication data |
| **Auth** | JWT (python-jose) + bcrypt | Registration & token-based auth |
| **Frontend** | Vue 3 + TypeScript + Vite | User interface |
| **Containerization** | Docker + Docker Compose | One-command deployment |
| **Reverse Proxy** | Nginx | Static files, API proxy, SSL |
| **CI/CD** | GitHub Actions | Auto build & deploy to ECS |

---

## Architecture

```
+---------+      +----------+      +----------+      +----------+
| Browser |----->|  Nginx   |----->| FastAPI  |----->|PostgreSQL|
| (Vue 3) |<-----| :443/ :80|<-----| Backend  |<-----|   (15)   |
+---------+      +----------+      +----------+      +----------+
                   (SSL)              |   ^
                                      v   |
                                 +----------+
                                 | PyTorch  |
                                 |  U-Net   |
                                 |  Model   |
                                 +----------+
```

---

## API Endpoints

| Method | Path | Description | Auth Required |
| :--- | :--- | :--- | :---: |
| `POST` | `/auth/register` | Register a new user | No |
| `POST` | `/auth/login` | Login, returns JWT token | No |
| `GET` | `/auth/me` | Get current user info | Yes |
| `POST` | `/predict` | Upload segmentation map, get facade | Yes |
| `GET` | `/health` | Health check | No |

### Quick API Test

```bash
# 1. Register
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"test","email":"test@example.com","password":"123456"}'

# 2. Login (get token)
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"test","password":"123456"}'
# Returns: {"access_token": "eyJ...", "token_type": "bearer"}

# 3. Generate facade
curl -X POST http://localhost:8000/predict \
  -H "Authorization: Bearer <your-token>" \
  -F "file=@semantic_map.png" \
  -o facade_output.png
```

---

## Quick Start

### Prerequisites

- Python 3.10+
- PostgreSQL 15+ (or Docker)
- Model weights file `backend/models/latest_net_G.pth`

### Option 1: Local Python

```bash
# 1. Clone
git clone <repo-url>
cd facade_fast

# 2. Install dependencies
pip install -r backend/requirements.txt

# 3. Configure environment
cp .env.example .env
# Edit .env, set DATABASE_URL to your PostgreSQL connection string

# 4. Initialize database
psql -U postgres -c "CREATE DATABASE facade_fast;"
psql -U postgres -d facade_fast -f backend/init.sql

# 5. Start server
uvicorn backend.main:app --reload --port 8000
```

Visit http://localhost:8000/docs for the Swagger UI.

### Option 2: Docker Compose (Recommended)

```bash
# Start all services
docker compose up -d

# View logs
docker compose logs -f
```

After startup:

- **Frontend**: http://localhost (served by Nginx)
- **API docs**: http://localhost/api/docs (via Nginx proxy)
- **PostgreSQL**: internal port 5432

### Option 3: Frontend Dev Mode

```bash
# Terminal 1 -- start backend
docker compose up -d db backend

# Terminal 2 -- start frontend dev server
cd frontend
npm ci
npm run dev
```

The frontend dev server runs at http://localhost:5173, with API requests proxied to the backend on port 8000.

---

## Project Structure

```
facade_fast/
  backend/                    # FastAPI backend
    main.py                   # Application entry point, route registration
    auth.py                   # Password hashing + JWT authentication
    database.py               # SQLAlchemy + PostgreSQL connection
    model_inference.py        # CycleGAN U-Net model inference
    models/
      user.py                 # User ORM model
    routers/
      auth.py                 # Register / Login API routes
    schemas/
      user.py                 # Pydantic request/response models
    models/
      latest_net_G.pth       # U-Net generator weights
    Dockerfile                # Backend Docker image
    entrypoint.sh             # Container entry point (wait for PG + start uvicorn)
    init.sql                  # Database schema initialization script
    requirements.txt          # Python dependencies
  frontend/                   # Vue 3 frontend
    src/
      views/
        LoginView.vue         # Login / Register page
        GenerateView.vue      # Facade generation page
      stores/auth.ts          # Pinia auth state management
      api/index.ts            # Axios API wrapper
      router/index.ts         # Vue Router configuration
    ...
  nginx/
    nginx.conf                # Nginx production config (SSL + reverse proxy)
  docker-compose.yml          # Multi-service orchestration
  .env.example                # Environment variable template
  .github/workflows/
    deploy.yml                # CI/CD: auto build & deploy to ECS
```

---

## Model

This project uses a **U-Net generator** (compatible with [pytorch-CycleGAN-and-pix2pix](https://github.com/junyanz/pytorch-CycleGAN-and-pix2pix)) to convert semantic segmentation maps into building facade images.

| Parameter | Value |
| :--- | :--- |
| Input channels | 3 (RGB) |
| Output channels | 3 (RGB) |
| Number of downsampling layers | 8 |
| Number of generator filters (ngf) | 96 |
| Input / output size | 256 x 256 pixels |
| Normalization | BatchNorm |
| Loss function | CycleGAN (original paper) |

The model weights file `backend/models/latest_net_G.pth` must be downloaded separately and is not included in the Git repository.

---

## Deployment

### Production Deployment (Alibaba Cloud ECS)

The project uses GitHub Actions for CI/CD:

1. Push to `main` branch triggers the pipeline
2. Action builds the frontend static files
3. Runs `docker compose up -d --build` to restart the backend
4. Cleans up Docker images older than 48 hours

### Nginx SSL Configuration

Place your SSL certificates in `/etc/nginx/certs/` on the server, or update the paths in `nginx/nginx.conf`.

---

## Environment Variables

| Variable | Description | Default |
| :--- | :--- | :--- |
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://facade_user:facade_pass@db:5432/facade_db` |
| `SECRET_KEY` | JWT signing key (must change in production) | - |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token expiration (minutes) | `30` |

---

## Roadmap

- [ ] Support more model architectures (Pix2Pix / Stable Diffusion)
- [ ] Batch inference
- [ ] Inference history & gallery
- [ ] Model training pipeline

---

## License

[MIT](LICENSE)
