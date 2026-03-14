# ScriptGenius AI - Specification

## 1. Project Overview

**Project Name:** ScriptGenius AI  
**Type:** Full-stack Web Application  
**Core Functionality:** Compare video scripts against a database of high-performing scripts using semantic similarity to suggest improvements  
**Target Users:** Content creators, video marketers, YouTubers

## 2. Technology Stack

- **Frontend:** Next.js 14 (App Router), Tailwind CSS, Shadcn UI
- **Backend:** Python FastAPI
- **Database:** Supabase (PostgreSQL)
- **AI/ML:** Ollama (local) with nomic-embed-text for embeddings
- **State Management:** React hooks

## 3. Database Schema (Supabase)

### Table: `scripts`
| Column | Type | Description |
|--------|------|-------------|
| id | UUID | Primary key |
| title | TEXT | Script title |
| content | TEXT | Full script content |
| hook | TEXT | The hook/opening section |
| category | TEXT | Content category (educational, entertainment, etc.) |
| performance_score | INTEGER | 1-100 rating |
| views | BIGINT | View count |
| engagement_rate | FLOAT | Engagement metric |
| created_at | TIMESTAMP | Creation timestamp |
| updated_at | TIMESTAMP | Last update |

### Table: `script_analysis`
| Column | Type | Description |
|--------|------|-------------|
| id | UUID | Primary key |
| original_script_id | UUID | FK to scripts |
| similar_scripts | JSONB | Array of similar script references |
| suggestions | TEXT | AI-generated improvement suggestions |
| created_at | TIMESTAMP | Analysis timestamp |

## 4. API Endpoints

### Backend (FastAPI - Port 8000)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /api/scripts | Create new script |
| GET | /api/scripts | List all scripts (with filters) |
| GET | /api/scripts/{id} | Get single script |
| PUT | /api/scripts/{id} | Update script |
| DELETE | /api/scripts/{id} | Delete script |
| POST | /api/analyze | Analyze script and find similar ones |
| GET | /api/health | Health check |

### Frontend (Next.js - Port 3000)

| Page | Route | Description |
|------|-------|-------------|
| Dashboard | / | Main dashboard with script list |
| Add Script | /scripts/new | Form to add new script |
| Script Detail | /scripts/[id] | View/edit individual script |
| Analyze | /analyze | Tool to analyze new scripts |

## 5. UI/UX Specification

### Color Palette
- **Primary:** #6366f1 (Indigo-500)
- **Secondary:** #0f172a (Slate-900)
- **Accent:** #22d3ee (Cyan-400)
- **Background:** #030712 (Gray-950)
- **Surface:** #111827 (Gray-900)
- **Border:** #1f2937 (Gray-800)
- **Text Primary:** #f9fafb (Gray-50)
- **Text Secondary:** #9ca3af (Gray-400)
- **Success:** #22c55e (Green-500)
- **Warning:** #f59e0b (Amber-500)
- **Error:** #ef4444 (Red-500)

### Typography
- **Font Family:** Inter (headings), JetBrains Mono (code/scripts)
- **Headings:** 
  - H1: 36px, font-weight 700
  - H2: 24px, font-weight 600
  - H3: 20px, font-weight 600
- **Body:** 16px, font-weight 400
- **Small:** 14px, font-weight 400

### Layout
- Sidebar navigation (240px width)
- Main content area with max-width 1400px
- Card-based design for scripts
- Responsive breakpoints: sm(640px), md(768px), lg(1024px)

### Components
1. **Sidebar** - Navigation, logo, quick stats
2. **ScriptCard** - Display script preview with performance metrics
3. **ScriptEditor** - Rich text editor for script content
4. **AnalyzePanel** - Input area for new scripts to analyze
5. **SimilarScriptsList** - Display similar scripts with similarity scores
6. **SuggestionsPanel** - AI-generated improvement suggestions
7. **StatsCard** - Display metrics (total scripts, avg score, etc.)
8. **SearchBar** - Filter scripts by category, performance

## 6. Functionality Specification

### Core Features

1. **Script Management**
   - Create, read, update, delete scripts
   - Categorize scripts by type
   - Track performance metrics (views, engagement)

2. **Semantic Search**
   - Generate embeddings using Ollama (nomic-embed-text)
   - Find top-k most similar scripts using cosine similarity
   - Display similarity scores

3. **AI Analysis**
   - Send similar scripts context to Ollama
   - Generate improvement suggestions
   - Save analysis history

### User Flows

1. **Add New Script**
   - User clicks "Add Script"
   - Fills in title, content, hook, category, performance data
   - Script saved to Supabase
   - Embedding generated and stored

2. **Analyze Script**
   - User pastes new script content
   - Backend generates embedding
   - Finds 5 most similar high-performing scripts
   - Ollama generates improvement suggestions
   - Results displayed in UI

## 7. Project Structure

```
/
├── frontend/                 # Next.js application
│   ├── app/
│   │   ├── page.tsx         # Dashboard
│   │   ├── layout.tsx       # Root layout
│   │   ├── scripts/
│   │   │   ├── page.tsx     # Script list
│   │   │   ├── new/page.tsx # Add script
│   │   │   └── [id]/page.tsx# Script detail
│   │   └── analyze/
│   │       └── page.tsx     # Analyze tool
│   ├── components/
│   │   ├── ui/              # Reusable UI components
│   │   ├── Sidebar.tsx
│   │   ├── ScriptCard.tsx
│   │   ├── ScriptEditor.tsx
│   │   ├── AnalyzePanel.tsx
│   │   └── SimilarScriptsList.tsx
│   ├── lib/
│   │   ├── supabase.ts      # Supabase client
│   │   └── utils.ts
│   └── package.json
├── backend/                  # FastAPI application
│   ├── main.py              # Main application
│   ├── routes/
│   │   ├── scripts.py       # Script CRUD
│   │   └── analyze.py       # Analysis endpoint
│   ├── services/
│   │   ├── ollama_service.py
│   │   └── supabase_service.py
│   ├── models/
│   │   └── schemas.py       # Pydantic models
│   └── requirements.txt
└── README.md
```

## 8. Environment Variables

### Backend (.env)
```
SUPABASE_URL=http://127.0.0.1:54321
SUPABASE_KEY=your_publishable_key_here
SUPABASE_SERVICE_KEY=your_service_key_here
OLLAMA_BASE_URL=http://localhost:11434
DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:54322/postgres
```

### Frontend (.env.local)
```
NEXT_PUBLIC_SUPABASE_URL=http://127.0.0.1:54321
NEXT_PUBLIC_SUPABASE_ANON_KEY=your_anon_key_here
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## 9. Acceptance Criteria

- [ ] User can add new scripts with title, content, hook, and metrics
- [ ] User can view list of all stored scripts
- [ ] User can edit and delete existing scripts
- [ ] User can paste a new script and get similar high-performing scripts
- [ ] Similarity search returns relevant results with scores
- [ ] AI suggestions are generated based on similar scripts
- [ ] UI is responsive and follows the design spec
- [ ] All Supabase operations work correctly
- [ ] Ollama embeddings are generated successfully
