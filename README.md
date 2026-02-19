# AutoDocFlow 🚀

A high-performance Document RAG (Retrieval-Augmented Generation) system built with **FastAPI**, **Celery**, **Redis**, and **PostgreSQL**.

Describes itself as: "The project that will carry your resume." 😉

## 🌟 Key Features

*   **Robust Backend Architecture**: Built with **FastAPI** for high performance and easy scalability.
*   **Asynchronous Processing**: Heavy tasks (OCR, Text Extraction) offloaded to **Celery** workers backed by **Redis**.
*   **Vector Search**: Semantic search implementation using **PostgreSQL** + `pgvector` for efficient document retrieval.
*   **Intelligent Extraction**: Automated document processing pipeline that extracts summary, type, and key details.
*   **Secure Auth**: JWT-based authentication with bcrypt password hashing.

## 🛠️ Tech Stack

*   **Backend**: FastAPI (Python 3.14+)
*   **Task Queue**: Celery + Redis
*   **Database**: PostgreSQL + pgvector
*   **AI/ML**: LangChain, Google Gemini, SentenceTransformers, Sumy (Local NLP)

## 🚀 Getting Started

### Prerequisites

*   Python 3.10+
*   PostgreSQL (with `pgvector` extension)
*   Redis

### Installation

1.  **Clone the repository**
    ```bash
    git clone https://github.com/yourusername/autoflow.git
    cd autoflow
    ```

2.  **Install Dependencies**
    *(Note: Includes CPU-optimized PyTorch by default)*
    ```bash
    pip install -r req.txt
    ```

3.  **Environment Setup**
    Create a `.env` file in the root directory:
    ```ini
    SECRET_KEY=your_secure_random_key
    # Ensure the user exists in your Postgres DB (e.g. 'devil')
    DATABASE_URL=postgresql+psycopg://devil:password@localhost/mydb
    REDIS_URL=redis://localhost:6379/0
    GOOGLE_API_KEY=your_google_api_key
    ```

4.  **Database Setup**
    If `pgvector` is not installed on your system, the app will auto-disable vector features.
    To enable full functionality:
    ```sql
    -- In psql (as superuser)
    CREATE EXTENSION vector;
    GRANT ALL ON SCHEMA public TO devil;
    ```
    Initialize tables:
    ```bash
    python -m app.db.create
    ```

### Running with Docker (Recommended) 🐳

The easiest way to run the application is with Docker Compose. This starts the API, Celery Worker, Redis, and PostgreSQL (with pgvector) in one go.

1.  **Build and Run**
    ```bash
    docker-compose up --build
    ```

2.  That's it! The API will be available at `http://localhost:8000`.

---

### Manual Installation (Local Dev)

1.  **Start Redis**
    ```bash
    redis-server
    ```

2.  **Start Celery Worker**
    ```bash
    celery -A app.tasks.celery_app worker --loglevel=info
    ```

3.  **Start FastAPI Server**
    ```bash
    uvicorn app.main:app --reload
    ```

## 📚 API Documentation

Once running, verify the API at:
*   Swagger UI: `http://localhost:8000/docs`
*   ReDoc: `http://localhost:8000/redoc`
