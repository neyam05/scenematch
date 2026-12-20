# SceneMatch

**Find a movie everyone wants to watch.**

SceneMatch is an AI-powered movie discovery and group recommendation platform that helps people decide what to watch together. Users can describe their preferences in natural language, discover relevant movies, and collaborate with friends through shared movie night rooms.

Built with Python, FastAPI, PostgreSQL, pgvector, and Sentence Transformers.

> **Project Status:** Active development. The recommendation engine, data ingestion pipeline, hybrid search, and initial group matching functionality are implemented locally. Collaborative rooms and the frontend are under development.

---

## The Problem

Choosing a movie with friends can take longer than watching one. Everyone has different preferences, streaming platforms offer overwhelming catalogs, and most recommendation systems focus on individual viewing habits.

SceneMatch aims to simplify this process by understanding what each person wants to watch and identifying movies that accommodate the group's collective preferences.

## How It Works

### Individual Movie Discovery

Users describe what they are in the mood for using natural language.

- "A psychological thriller with an unexpected ending."
- "A movie about fashion, ambition, and working in a big city."
- "A feel-good romantic comedy set in Europe."
- "A science fiction movie about surviving in space."

SceneMatch combines semantic similarity and keyword relevance to retrieve movies from its database.

### Group Movie Matching

The group experience is designed around five steps.

1. **Create a room** — Start a movie night and receive a unique room code.
2. **Invite friends** — Share the code with other participants.
3. **Submit preferences** — Each participant describes what they want to watch.
4. **Generate recommendations** — SceneMatch evaluates individual preferences and combines them into a shared ranking.
5. **Vote and decide** — Participants vote on shortlisted movies to determine the final selection.

Room management is currently under development, with voting planned for a future release.

### Example Scenario

Three friends are trying to decide what to watch.

| Participant | Preference |
|---|---|
| Neya | A psychological thriller with unexpected plot twists |
| Sarah | A romantic movie with complicated relationships |
| Alex | A mystery involving a disappearance |

SceneMatch independently retrieves relevant movies for each participant and calculates a collective ranking.

A movie such as *Gone Girl* could appeal to the group through its combination of psychological suspense, complicated relationships, and a mysterious disappearance.

---

## Features

### Implemented

- Natural language movie discovery
- Semantic search using transformer-based embeddings
- PostgreSQL full-text keyword search
- Hybrid search using Reciprocal Rank Fusion
- Genre-based filtering
- Automated movie metadata ingestion from TMDB
- Persistent vector storage using pgvector
- In-memory caching for external API requests
- Retrieval benchmarking and relevance evaluation
- Group recommendation aggregation and ranking

### In Development

- Collaborative movie night rooms
- Unique room invitation codes
- Participant authentication
- Individual preference submission
- Room state management

### Planned

- Real-time participant updates
- Group voting and winner selection
- Interactive Next.js frontend
- Streaming platform availability
- Cloud deployment
- Expanded movie catalog

---

## System Architecture

SceneMatch separates movie ingestion, retrieval, and group recommendation logic into distinct backend components.

```mermaid
flowchart TD
    A[TMDB API] --> B[Data Ingestion Pipeline]
    B --> C[(PostgreSQL)]
    C --> D[Sentence Transformers]
    D --> E[(pgvector Embeddings)]

    F[User Preferences] --> G[FastAPI]
    G --> H[Semantic Search]
    G --> I[Keyword Search]

    E --> H
    C --> I

    H --> J[Reciprocal Rank Fusion]
    I --> J

    J --> K[Individual Recommendations]
    K --> L[Group Ranking Engine]
    L --> M[Group Recommendations]
```

---

## Technology Stack

| Category | Technologies |
|---|---|
| Language | Python |
| Backend | FastAPI, Pydantic |
| Database | PostgreSQL, pgvector |
| Database Access | SQLAlchemy |
| Machine Learning | Sentence Transformers, PyTorch |
| Search | Vector Similarity, PostgreSQL Full-Text Search |
| Ranking | Reciprocal Rank Fusion |
| External APIs | TMDB API |
| HTTP Client | HTTPX |
| Infrastructure | Docker, Docker Compose |
| Version Control | Git, GitHub |

---

## Data Ingestion Pipeline

SceneMatch retrieves movie metadata from The Movie Database (TMDB) API and processes it through an automated ingestion pipeline.

### Pipeline Stages

1. Retrieve movie metadata across multiple API pages.
2. Remove duplicate movie records using TMDB identifiers.
3. Transform API responses into a consistent database schema.
4. Insert or update movie and genre records in PostgreSQL.
5. Establish many-to-many relationships between movies and genres.
6. Generate and store vector embeddings for semantic retrieval.

Database upserts allow the ingestion pipeline to run repeatedly while preventing duplicate movie records.

### Current Dataset

| Metric | Count |
|---|---:|
| Movies | 418 |
| Genres | 19 |
| Movie-Genre Relationships | 1,187 |
| Generated Embeddings | 418 |
| Embedding Dimensions | 384 |

The dataset represents a development snapshot and will expand as the platform evolves.

---

## Recommendation Engine

SceneMatch supports three retrieval strategies to evaluate how different search approaches affect recommendation quality.

### 1. Semantic Search

Semantic search retrieves movies based on the meaning of a user's request.

SceneMatch uses the `all-MiniLM-L6-v2` Sentence Transformers model to generate 384-dimensional vector embeddings for movie metadata and user queries.

Embeddings are stored in PostgreSQL using pgvector and compared using cosine similarity.

For example, a search for:

> "An astronaut struggling to survive on another planet"

can retrieve relevant space survival movies even when their descriptions use different wording.

### 2. Keyword Search

Keyword search uses PostgreSQL's native full-text search capabilities to identify explicit matches between user queries and movie metadata.

The implementation includes:

- Text normalization and stemming
- Weighted title and description matching
- Generated `tsvector` columns
- GIN indexing
- Relevance ranking using `ts_rank`
- Flexible keyword matching for natural language queries

Movie titles receive greater weight than descriptions to prioritize direct title matches.

### 3. Hybrid Search

Hybrid search combines semantic and keyword retrieval through Reciprocal Rank Fusion (RRF).

Each retrieval method independently generates a ranked list of movies. The results are combined using their relative ranking positions.

$$
RRF(d) = \sum_{r \in R} \frac{1}{k + rank_r(d)}
$$

Where:

- `d` represents a candidate movie.
- `R` represents the retrieval methods.
- `rank_r(d)` represents the movie's position within a retrieval method.
- `k` is a smoothing constant set to 60.

Rank-based fusion allows SceneMatch to combine retrieval methods whose raw relevance scores operate on different numerical scales.

---

## Group Recommendation Algorithm

Group matching extends individual movie retrieval to accommodate multiple participants with different preferences.

### Ranking Process

1. Execute an independent hybrid search for each participant.
2. Retrieve up to 30 candidate movies per participant.
3. Aggregate candidates using their unique movie identifiers.
4. Calculate weighted relevance scores using semantic and keyword rankings.
5. Average candidate contributions across all group members.
6. Return the highest-ranked movies alongside participant coverage information.

The current implementation supports groups of 2–10 participants.

### Example Request

`POST /groups/recommendations`

```json
{
  "preferences": [
    "A psychological thriller with unexpected plot twists",
    "A romantic movie with complicated relationships",
    "A mystery involving a disappearance"
  ]
}
```

### Example Recommendation

```json
{
  "id": 210577,
  "title": "Gone Girl",
  "rating": 7.89,
  "member_support": 2,
  "group_size": 3,
  "group_score": 0.07919,
  "coverage_percentage": 66.67
}
```

The example shows selected fields from a development response.

Member coverage represents the percentage of participants whose candidate lists contained a particular movie. It provides additional context about how broadly a recommendation appeared across the group.

---

## Evaluation and Benchmarking

SceneMatch includes a benchmarking framework for comparing retrieval quality and response latency across semantic, keyword, and hybrid search.

### Evaluation Methodology

- 10 natural language search queries
- 3 retrieval strategies
- 3 timed repetitions per query and strategy
- 90 total timed requests
- Top 5 recommendations evaluated per query
- 110 unique query-movie relevance judgments
- Warm-request latency measurements

The evaluation set covers multiple genres and search intents, including psychological thrillers, romantic comedies, science fiction, fashion, survival, and organized crime.

### Benchmark Results

| Retrieval Method | Precision@5 | MRR@5 | Median Latency |
|---|---:|---:|---:|
| Keyword | 32% | 0.542 | **30.8 ms** |
| Semantic | 34% | 0.683 | 123.7 ms |
| Hybrid | **38%** | **0.808** | 157.9 ms |

### Evaluation Metrics

**Precision@5**

Measures the proportion of relevant movies among the first five recommendations.

**Mean Reciprocal Rank (MRR@5)**

Measures how early the first relevant recommendation appears within the top five results.

**Median Latency**

Measures the median response time across warmed requests for each retrieval strategy.

### Findings

- Hybrid search achieved the highest Precision@5 and MRR@5 in the current evaluation.
- Hybrid search improved Precision@5 by 4 percentage points over semantic search.
- Hybrid search improved MRR@5 by approximately 18% relative to semantic search.
- Keyword search produced the lowest median response latency.
- Hybrid retrieval introduced additional latency in exchange for improved aggregate relevance on the evaluation set.

### Evaluation Limitations

These results are preliminary and reflect a small development dataset.

Of the 110 relevance judgments, 107 were AI-assisted and 3 were manually labeled. The same query set was used during retrieval tuning and evaluation, which may introduce bias.

Future evaluation will incorporate larger datasets, independent test queries, additional human relevance judgments, and real user feedback.

---

## Engineering Challenges and Decisions

### Improving Keyword Retrieval

The initial keyword search implementation required every search term to appear in a movie's metadata.

Natural language queries frequently contained descriptive words that prevented otherwise relevant movies from matching. This resulted in zero keyword candidates across all 10 initial evaluation queries.

The retrieval logic was updated to support more flexible keyword matching and remove low-value search terms.

Keyword retrieval subsequently returned candidates for all 10 evaluation queries.

### Combining Different Relevance Scores

Semantic similarity and PostgreSQL full-text relevance scores use different numerical scales, making direct score aggregation difficult.

Reciprocal Rank Fusion was introduced to combine results using relative ranking positions.

### Balancing Group Preferences

Early versions of the group recommendation algorithm prioritized movies appearing in the greatest number of participant candidate lists.

This allowed weak matches shared across several participants to outrank stronger individual matches.

During testing, *A Minecraft Movie* ranked first for a group requesting psychological thrillers, complicated relationships, and mysterious disappearances.

The ranking algorithm was revised to account for the strength of each participant's semantic and keyword matches. The movie subsequently moved from first to seventh place for the same group request.

Further evaluation is needed to measure how consistently the algorithm balances individual relevance and collective satisfaction.

### Managing Model Initialization Latency

Initial search requests experienced significantly higher latency due to model initialization.

Benchmarking was separated into warm-request measurements to distinguish steady-state retrieval performance from initialization overhead.

---

## Project Structure

```text
scenematch/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── database.py
│   │   ├── tmdb.py
│   │   ├── ingestion.py
│   │   ├── embeddings.py
│   │   ├── hybrid.py
│   │   ├── evaluation.py
│   │   └── benchmark.py
│   └── requirements.txt
├── docker-compose.yml
├── .gitignore
└── README.md
```

### Backend Components

| File | Responsibility |
|---|---|
| `main.py` | FastAPI application and API endpoints |
| `database.py` | Database connections and session management |
| `tmdb.py` | External movie metadata integration |
| `ingestion.py` | Movie ingestion and database population |
| `embeddings.py` | Vector embedding generation and storage |
| `hybrid.py` | Semantic, keyword, and hybrid retrieval |
| `evaluation.py` | Search result inspection and latency evaluation |
| `benchmark.py` | Comparative retrieval benchmarking |

Group matching and collaborative room modules are currently being developed locally.

---

## Getting Started

### Prerequisites

- Python 3.13
- Docker Desktop
- Docker Compose
- Git
- TMDB API Read Access Token

### 1. Clone the Repository

```bash
git clone https://github.com/neyam05/scenematch.git
cd scenematch
```

### 2. Create a Virtual Environment

```bash
cd backend
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file inside the `backend` directory.

Configure your TMDB credentials and PostgreSQL connection settings to match `docker-compose.yml` and `app/database.py`.

```env
TMDB_ACCESS_TOKEN=your_tmdb_read_access_token

POSTGRES_USER=scenematch
POSTGRES_PASSWORD=your_local_password
POSTGRES_DB=scenematch

DATABASE_URL=postgresql+psycopg://scenematch:your_local_password@localhost:5432/scenematch
```

Ensure the database URL uses the PostgreSQL driver installed by the project.

Keep credentials in your local environment file and exclude them from version control.

A TMDB access token can be obtained through the [TMDB Developer Portal](https://developer.themoviedb.org/).

### 5. Start PostgreSQL

Return to the project root.

```bash
cd ..
docker compose --env-file backend/.env up -d
```

Verify that the database container is running.

```bash
docker ps
```

### 6. Initialize the Database

Connect to PostgreSQL.

```bash
docker exec -it scenematch_db psql -U scenematch -d scenematch
```

Create the core database schema.

```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS movies (
    id INTEGER PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    rating NUMERIC(4,2),
    runtime INTEGER,
    release_date DATE,
    poster_path TEXT,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    embedding VECTOR(384),
    search_vector TSVECTOR GENERATED ALWAYS AS (
        setweight(
            to_tsvector('english', COALESCE(title, '')),
            'A'
        )
        ||
        setweight(
            to_tsvector('english', COALESCE(description, '')),
            'B'
        )
    ) STORED
);

CREATE TABLE IF NOT EXISTS genres (
    id INTEGER PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS movie_genres (
    movie_id INTEGER REFERENCES movies(id)
        ON DELETE CASCADE,
    genre_id INTEGER REFERENCES genres(id)
        ON DELETE CASCADE,
    PRIMARY KEY (movie_id, genre_id)
);

CREATE INDEX IF NOT EXISTS idx_movies_search_vector
ON movies USING GIN (search_vector);
```

Exit PostgreSQL.

```sql
\q
```

### 7. Populate the Movie Database

```bash
cd backend
python -m app.ingestion
```

### 8. Generate Movie Embeddings

```bash
python -m app.embeddings
```

The first execution downloads the Sentence Transformers model.

### 9. Start the API

```bash
python -m uvicorn app.main:app --reload
```

The application will be available at:

- API — http://127.0.0.1:8000
- Swagger UI — http://127.0.0.1:8000/docs
- ReDoc — http://127.0.0.1:8000/redoc

---

## Running Benchmarks

With the API running, open a second terminal and activate the backend virtual environment.

```bash
python -m app.benchmark
```

The benchmark compares semantic, keyword, and hybrid retrieval across the evaluation queries, records response latency, and supports relevance labeling for search quality assessment.

---

## Roadmap

### Phase 1 — Data Infrastructure

- [x] TMDB API integration
- [x] PostgreSQL database
- [x] Docker containerization
- [x] Automated movie ingestion
- [x] Relational genre mapping
- [x] API response caching

### Phase 2 — AI-Powered Retrieval

- [x] Transformer-based embeddings
- [x] Vector similarity search
- [x] Full-text keyword search
- [x] Hybrid retrieval
- [x] Reciprocal Rank Fusion
- [x] Retrieval benchmarking

### Phase 3 — Collaborative Recommendations

- [x] Multi-user preference aggregation
- [x] Group recommendation ranking
- [x] Participant coverage calculations
- [ ] Complete room management
- [ ] Participant authentication
- [ ] Real-time room synchronization
- [ ] Group voting
- [ ] Final movie selection

### Phase 4 — Frontend and Deployment

- [ ] Next.js and TypeScript frontend
- [ ] Responsive movie discovery interface
- [ ] Interactive group rooms
- [ ] Automated integration tests
- [ ] CI/CD pipeline
- [ ] Cloud deployment
- [ ] User acceptance testing

---

## Future Improvements

- Expand the movie catalog and automate scheduled metadata updates.
- Incorporate streaming service availability and runtime constraints.
- Evaluate retrieval performance using independent human-labeled queries.
- Introduce personalized recommendations using historical user feedback.
- Evaluate vector indexing strategies as the dataset grows.
- Measure group satisfaction and recommendation fairness through user testing.

---

## Acknowledgments

Movie metadata is provided by [The Movie Database (TMDB)](https://www.themoviedb.org/).

This product uses the TMDB API but is not endorsed or certified by TMDB.

Embedding generation is powered by [Sentence Transformers](https://www.sbert.net/) using the [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) model.

---

## Author

**Neya Murugesan**

Computer Science | Artificial Intelligence Concentration  
University of South Carolina

[GitHub](https://github.com/neyam05) · [LinkedIn](https://www.linkedin.com/in/neyamurugesan)