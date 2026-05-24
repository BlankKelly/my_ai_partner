# My AI Partner

A personal AI assistant that supports skills/plugins, streaming responses, and integrates with cloud LLM services like DeepSeek and Qwen.

## Project Structure

```
my-ai-partner/
├── backend/           # Python FastAPI backend
│   ├── app/
│   │   ├── api/      # API routes (chat, skills)
│   │   ├── core/     # Configuration
│   │   ├── models/   # Data models
│   │   └── services/ # Business logic (LLM, Skill)
│   ├── skills/       # Skill storage directory
│   └── requirements.txt
│
└── frontend/          # React + TypeScript frontend
    ├── src/
    │   ├── pages/    # Chat & Skill Manager pages
    │   ├── services/ # API client
    │   └── stores/   # Zustand state management
    └── package.json
```

## Setup

### Backend

```bash
cd backend
cp .env.example .env
# Edit .env with your API keys
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

## Skill Format

Skills use SKILL.md format with YAML frontmatter:

```markdown
---
name: my-skill
description: What this skill does
parameters:           # Optional
  type: object
  properties:
    input:
      type: string
---

# My Skill

Instructions for the LLM...
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/chat` | POST | Stream chat with LLM |
| `/api/skills` | GET | List all skills |
| `/api/skills/import` | POST | Import skill from URL |
| `/api/skills/local` | POST | Add local skill |
| `/api/skills/{name}` | DELETE | Delete skill |

## Environment Variables

- `OPENAI_API_KEY` - API key for LLM service
- `OPENAI_BASE_URL` - API base URL (default: DeepSeek)
- `DEFAULT_MODEL` - Model name (default: deepseek-chat)
