# pg_settingsDB

A web-based UI for viewing, modifying, and tracking PostgreSQL database configuration settings with validation, audit history, and rollback capabilities.

## Features

- **View Settings**: Browse all PostgreSQL configuration parameters with search, filtering by category/context
- **Modify Settings**: Edit runtime-modifiable parameters with type-aware validation
- **Change Tracking**: Full audit trail of all configuration changes
- **Rollback**: Revert any change to its previous value
- **Role-Based Access**: Viewer, Operator, Admin, and Super Admin roles

## Tech Stack

- **Backend**: Python 3.12 + FastAPI + psycopg3
- **Frontend**: React 19 + TypeScript + Vite + Tailwind CSS
- **Database**: PostgreSQL 16
- **Auth**: JWT with RBAC

## Quick Start

### Docker Compose (recommended)

```bash
docker compose up --build
```

- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

### Manual Setup

**Backend:**
```bash
cd backend
pip install -e .
cp .env.example .env  # edit with your DB connection
uvicorn app.main:app --reload
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

## Demo Credentials

| Username | Password | Role |
|----------|----------|------|
| admin | admin | Super Admin |
| operator | operator | Operator |
| viewer | viewer | Viewer |

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /api/v1/auth/login | Authenticate |
| GET | /api/v1/settings | List all settings |
| GET | /api/v1/settings/{name} | Get single setting |
| POST | /api/v1/settings/{name} | Update a setting |
| POST | /api/v1/settings/batch | Batch update |
| GET | /api/v1/settings/history | Change history |
| POST | /api/v1/settings/rollback/{id} | Rollback a change |

## Project Structure

```
pg_settingsDB/
├── backend/
│   ├── app/
│   │   ├── api/          # Route handlers
│   │   ├── core/         # Config, auth, database
│   │   ├── schemas/      # Pydantic models
│   │   └── services/     # Business logic
│   ├── Dockerfile
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── components/   # React components
│   │   ├── pages/        # Page components
│   │   ├── stores/       # Zustand stores
│   │   ├── lib/          # Utilities
│   │   └── types/        # TypeScript types
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml
└── README.md
```

## License

MIT
