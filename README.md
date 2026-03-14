# ScriptGenius AI

<p align="center">
  <img src="https://img.shields.io/badge/Next.js-14-black?style=for-the-badge&logo=next.js" alt="Next.js">
  <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi" alt="FastAPI">
  <img src="https://img.shields.io/badge/Supabase-3ECF8E?style=for-the-badge&logo=supabase" alt="Supabase">
  <img src="https://img.shields.io/badge/Ollama-FF5722?style=for-the-badge" alt="Ollama">
  <img src="https://img.shields.io/badge/Python-3.11-blue?style=for-the-badge&logo=python" alt="Python">
</p>

<p align="center">
  A local-first AI tool that compares your video scripts against a database of high-performing scripts using semantic similarity and RAG-based AI rewriting.
</p>

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Features](#features)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Running the Application](#running-the-application)
- [API Documentation](#api-documentation)
- [Usage Guide](#usage-guide)
- [Project Structure](#project-structure)
- [Database Schema](#database-schema)
- [Environment Variables](#environment-variables)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [License](#license)

---

## Overview

**ScriptGenius AI** is a local, privacy-focused tool designed for content creators, video marketers, and YouTubers who want to improve their video scripts by learning from their best-performing content.

The application uses:
- **Semantic Search**: Find similar high-performing scripts using Ollama embeddings
- **RAG (Retrieval-Augmented Generation)**: Rewrite scripts based on the "vibe" of your best content
- **Local AI**: All processing happens locally using Ollama (no external API calls)

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        FRONTEND (Next.js)                       │
│                     http://localhost:3000                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────┐     ┌──────────────┐     ┌──────────────┐  │
│  │   Dashboard  │────▶│  Add Script  │────▶│   Analyze    │  │
│  │   /         │     │ /scripts/new │     │  /analyze    │  │
│  └──────────────┘     └──────────────┘     └──────────────┘  │
│                                                                  │
└────────────────────────────┬────────────────────────────────────┘
                             │ HTTP REST API
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                      BACKEND (FastAPI)                          │
│                     http://localhost:8000                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────┐     ┌──────────────┐     ┌──────────────┐  │
│  │   /scripts   │     │  /analyze    │     │  /rewrite    │  │
│  │    (CRUD)    │     │ (suggestions)│     │    (RAG)     │  │
│  └──────────────┘     └──────────────┘     └──────────────┘  │
│                                                                  │
└────────────────────────────┬────────────────────────────────────┘
                             │
        ┌────────────────────┼────────────────────┐
        ▼                    ▼                    ▼
┌──────────────┐   ┌──────────────────┐  ┌──────────────┐
│   Supabase   │   │     Ollama       │  │  PostgreSQL  │
│   (Storage)  │   │ (Embeddings + LLM)│  │  (Database)  │
└──────────────┘   └──────────────────┘  └──────────────┘
```

---

## Tech Stack

| Component | Technology | Version |
|-----------|------------|---------|
| Frontend | Next.js | 14.2.x |
| UI Framework | React | 18.x |
| Styling | Tailwind CSS | 3.4.x |
| UI Components | Radix UI + Shadcn | Latest |
| Backend | FastAPI | 0.115.x |
| Database | PostgreSQL (Supabase Local) | 15.x |
| ORM | psycopg2 | 2.9.x |
| AI/ML | Ollama | Latest |
| Embeddings | Nomic Embed Text | Latest |
| LLM | Qwen 3 (8B) | Latest |

---

## Features

### 1. Script Management
- Create, read, update, and delete video scripts
- Track performance metrics (views, engagement rate, performance score)
- Categorize scripts by content type
- Rich text editor for script content

### 2. Semantic Search
- Generate embeddings using Nomic Embed Text
- Cosine similarity-based matching
- Find top-k most similar high-performing scripts
- Real-time similarity scores

### 3. AI Analysis & Suggestions
- Context-aware improvement suggestions
- Based on similar high-performing scripts
- Focus areas: hook, structure, pacing, CTA

### 4. RAG-Based Script Rewriting
- Rewrite scripts to match viral patterns
- Uses Qwen3 8B for high-quality output
- Learns from your best-performing content
- Maintains your core message while improving style

---

## Prerequisites

### Software Requirements
- **Node.js** 18.x or higher
- **Python** 3.10 or higher
- **Ollama** installed and running
- **Supabase CLI** (for local development)

### Ollama Models
```bash
# Pull required models
ollama pull nomic-embed-text
ollama pull qwen3:8b
```

### System Resources
- **RAM**: 16GB+ recommended (8GB minimum)
- **Storage**: 10GB+ for models and data
- **OS**: Windows 10/11, macOS, or Linux

---

## Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd "AI powered Script Optmizer"
```

### 2. Backend Setup

```bash
cd backend

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install
```

---

## Configuration

### Environment Variables

#### Backend (`.env`)

```env
# Supabase Configuration
SUPABASE_URL=http://127.0.0.1:54321
SUPABASE_KEY=sb_publishable_your_key_here
SUPABASE_SERVICE_KEY=sb_secret_your_key_here
DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:54322/postgres

# Ollama Configuration
OLLAMA_BASE_URL=http://localhost:11434
```

#### Frontend (`.env.local`)

```env
NEXT_PUBLIC_SUPABASE_URL=http://127.0.0.1:54321
NEXT_PUBLIC_SUPABASE_ANON_KEY=sb_publishable_your_key_here
NEXT_PUBLIC_API_URL=http://localhost:8000
```

> **Note**: Replace the placeholder keys with your actual Supabase local credentials.

---

## Running the Application

### Step 1: Start Supabase Local

```bash
# Using Supabase CLI
supabase start

# Or using Docker
docker run -d --name supabase-local \
  -e POSTGRES_PASSWORD=postgres \
  -p 54322:5432 \
  supabase/postgres
```

### Step 2: Initialize Database

```bash
cd backend
python setup_db.py
```

This creates the required tables:
- `scripts` - Stores video scripts with embeddings

### Step 3: (Optional) Seed Sample Data

```bash
cd backend
python seed_data.py
```

This adds 5 sample high-performing scripts with pre-computed embeddings for testing.

### Step 4: Start the Backend

```bash
cd backend
python main.py
```

The API will be available at `http://localhost:8000`

#### Alternative: Using Uvicorn directly

```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### Step 5: Start the Frontend

```bash
cd frontend

# Development mode
npm run dev

# Production mode
npm run build
npm run start
```

The application will be available at `http://localhost:3000`

---

## API Documentation

### Base URL
```
http://localhost:8000
```

### Endpoints

#### Health Check
```
GET /api/health
```

**Response:**
```json
{
  "status": "healthy",
  "service": "Script Optimizer API"
}
```

---

#### Get All Scripts
```
GET /api/scripts
```

**Response:**
```json
[
  {
    "id": "uuid",
    "title": "How I Made $10,000",
    "content": "Full script content...",
    "hook": "What if I told you...",
    "category": "Educational",
    "performance_score": 95,
    "views": 2500000,
    "engagement_rate": 0.12,
    "created_at": "2024-01-01T00:00:00Z"
  }
]
```

---

#### Create Script
```
POST /api/scripts
```

**Request Body:**
```json
{
  "title": "My Viral Script",
  "content": "Full script content...",
  "hook": "Opening hook...",
  "category": "Tutorial",
  "performance_score": 75,
  "views": 100000,
  "engagement_rate": 0.08
}
```

---

#### Get Single Script
```
GET /api/scripts/{script_id}
```

---

#### Update Script
```
PUT /api/scripts/{script_id}
```

---

#### Delete Script
```
DELETE /api/scripts/{script_id}
```

---

#### Analyze Script (Get Suggestions)
```
POST /api/analyze
```

**Request Body:**
```json
{
  "content": "Your script content to analyze...",
  "top_k": 5
}
```

**Response:**
```json
{
  "suggestions": "Here are actionable suggestions...",
  "similar_scripts": [
    {
      "id": "uuid",
      "title": "Similar Script Title",
      "hook": "Similar hook...",
      "category": "Educational",
      "performance_score": 92,
      "views": 5000000,
      "similarity": 0.85
    }
  ]
}
```

---

#### Rewrite Script (RAG-Based)
```
POST /api/rewrite
```

**Request Body:**
```json
{
  "content": "Your script to rewrite...",
  "top_k": 3
}
```

**Response:**
```json
{
  "rewritten_script": "Your rewritten script with viral elements...",
  "similar_scripts": [
    {
      "id": "uuid",
      "title": "Reference Script",
      "similarity": 0.82
    }
  ]
}
```

---

### Interactive API Documentation

FastAPI provides automatic interactive documentation:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

## Usage Guide

### 1. Adding Your First Scripts

1. Navigate to the Dashboard (http://localhost:3000)
2. Click **Add Script**
3. Enter your script details:
   - **Title**: Descriptive title
   - **Hook**: The opening 3-5 seconds
   - **Full Content**: Complete script
   - **Category**: Educational, Entertainment, Tutorial, etc.
   - **Performance Score**: 1-100 rating
   - **Views**: Total view count
   - **Engagement Rate**: 0.0-1.0

> **Tip**: Add at least 5-10 high-performing scripts to get better recommendations.

### 2. Analyzing a New Script

1. Go to **Analyze** from the sidebar
2. Paste your script or hook in the text area
3. Click **Analyze & Get Suggestions**
4. Review:
   - AI-generated improvement suggestions
   - Similar high-performing scripts from your database
   - Similarity scores

### 3. Rewriting with AI

1. On the Analyze page, paste your script
2. Click **Rewrite with AI**
3. The AI will:
   - Find similar high-performing scripts
   - Extract viral patterns and structures
   - Rewrite your script while maintaining your message

---

## Project Structure

```
AI-Powered-Script-Optimizer/
│
├── frontend/                        # Next.js 14 Application
│   ├── app/                        # App Router Pages
│   │   ├── page.tsx              # Dashboard
│   │   ├── layout.tsx             # Root Layout
│   │   ├── globals.css            # Global Styles
│   │   ├── scripts/
│   │   │   ├── new/page.tsx      # Add Script Page
│   │   │   └── [id]/page.tsx    # Edit Script Page
│   │   └── analyze/
│   │       └── page.tsx          # Analyze/Rewrite Page
│   │
│   ├── components/                # React Components
│   │   ├── ui/                   # Reusable UI Components
│   │   │   ├── button.tsx
│   │   │   ├── card.tsx
│   │   │   ├── input.tsx
│   │   │   ├── label.tsx
│   │   │   ├── select.tsx
│   │   │   └── textarea.tsx
│   │   ├── Sidebar.tsx
│   │   └── ScriptCard.tsx
│   │
│   ├── lib/                      # Utilities
│   │   ├── supabase.ts           # Supabase Client
│   │   └── utils.ts              # Helper Functions
│   │
│   ├── package.json
│   ├── tailwind.config.ts
│   ├── tsconfig.json
│   └── .env.local
│
├── backend/                        # FastAPI Application
│   ├── main.py                    # Application Entry Point
│   ├── routes/                    # API Routes
│   │   ├── __init__.py
│   │   ├── scripts.py             # Script CRUD Endpoints
│   │   └── analyze.py             # Analyze & Rewrite Endpoints
│   │
│   ├── services/                  # Business Logic
│   │   ├── __init__.py
│   │   ├── ollama_service.py      # Ollama Integration
│   │   └── supabase_service.py    # Database Operations
│   │
│   ├── models/                    # Pydantic Schemas
│   │   ├── __init__.py
│   │   └── schemas.py
│   │
│   ├── setup_db.py                # Database Initialization
│   ├── seed_data.py               # Sample Data Seeding
│   ├── requirements.txt
│   ├── .env
│   └── README.md
│
├── SPEC.md                         # Detailed Specification
└── README.md                       # This File
```

---

## Database Schema

### Table: `scripts`

| Column | Type | Description | Constraints |
|--------|------|-------------|-------------|
| `id` | UUID | Unique identifier | PRIMARY KEY |
| `title` | TEXT | Script title | NOT NULL |
| `content` | TEXT | Full script content | |
| `hook` | TEXT | Opening hook (first 3-5 seconds) | |
| `category` | TEXT | Content category | DEFAULT 'Other' |
| `performance_score` | INTEGER | 1-100 performance rating | DEFAULT 50 |
| `views` | BIGINT | Total view count | DEFAULT 0 |
| `engagement_rate` | FLOAT | Engagement metric (0-1) | DEFAULT 0.05 |
| `embedding` | VECTOR(768) | Nomic embed text vector | |
| `created_at` | TIMESTAMP | Creation timestamp | DEFAULT NOW() |
| `updated_at` | TIMESTAMP | Last update timestamp | DEFAULT NOW() |

### Indexes

```sql
CREATE INDEX idx_scripts_category ON scripts(category);
CREATE INDEX idx_scripts_performance ON scripts(performance_score DESC);
CREATE INDEX idx_scripts_created ON scripts(created_at DESC);
```

---

## Troubleshooting

### Port Already in Use

If you get `Error: listen EADDRINUSE`:

```bash
# Windows
netstat -ano | findstr :8000
taskkill /PID <process_id> /F

# macOS/Linux
lsof -i :8000
kill -9 <process_id>
```

### Ollama Not Running

```bash
# Check Ollama status
ollama list

# Start Ollama service
ollama serve
```

### Database Connection Failed

1. Verify Supabase is running:
```bash
supabase status
```

2. Check DATABASE_URL in `.env`

### Embeddings Not Being Found

Ensure scripts have embeddings:
```bash
cd backend
python -c "
import psycopg2, os
from dotenv import load_dotenv
load_dotenv()
conn = psycopg2.connect(os.getenv('DATABASE_URL'))
cur = conn.cursor()
cur.execute('SELECT COUNT(*) FROM scripts WHERE embedding IS NOT NULL')
print('Scripts with embeddings:', cur.fetchone()[0])
"
```

---

## Performance Optimization

### For Large Script Databases

1. **Index Optimization**: Add pgvector index
```sql
CREATE INDEX idx_scripts_embedding ON scripts USING ivfflat (embedding vector_cosine_ops);
```

2. **Batch Processing**: Process multiple scripts at once
3. **Caching**: Cache frequently queried embeddings

### For Faster LLM Responses

1. Use smaller models for quick tasks
2. Limit context length in prompts
3. Use streaming for long outputs

---

## Security Considerations

1. **Local-Only**: All data stays on your machine
2. **No External APIs**: No data sent to third parties
3. **Environment Variables**: Never commit secrets to version control
4. **Input Validation**: Pydantic schemas validate all inputs
5. **CORS**: Configure allowed origins in production

---

## Extending the Application

### Adding New Features

1. **New Analysis Types**: Add endpoints in `routes/analyze.py`
2. **Custom UI Components**: Add in `components/ui/`
3. **Additional Metrics**: Extend database schema

### Integrating Other LLMs

Modify `services/ollama_service.py` to use different models:

```python
self.chat_model = "llama3:8b"  # Or other Ollama models
```

### Adding Vector Search

Install pgvector for native similarity search:

```bash
pip install pgvector
```

---

## Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## License

This project is licensed under the MIT License - see the LICENSE file for details.

---

## Acknowledgments

- [Next.js](https://nextjs.org/) - React framework
- [FastAPI](https://fastapi.tiangolo.com/) - Modern Python web framework
- [Ollama](https://ollama.ai/) - Local AI runtime
- [Supabase](https://supabase.com/) - Open source Firebase alternative
- [Radix UI](https://www.radix-ui.com/) - Unstyled UI components

---

## Support

If you encounter any issues:

1. Check the [Troubleshooting](#troubleshooting) section
2. Review the [API Documentation](#api-documentation)
3. Open an issue on GitHub

---

<p align="center">
  Made with ❤️ for content creators
</p>
