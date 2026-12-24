# EduMind AI architecture

The React client calls the Flask REST API through Axios. JWTs are held in browser local storage for this demonstrator and are sent only in the `Authorization: Bearer` header. A production implementation should use a short-lived access token plus an httpOnly refresh-token cookie.

```text
React + Tailwind  ->  Flask REST API  ->  SQLAlchemy  ->  PostgreSQL
       |                    |                 |
       |                    |                 +-> normalized learning, content, and profile data
       |                    +-> local/OpenAI/Hugging Face provider boundary
       +-> Axios + JWT       +-> storage abstraction for document and media files
```

## Recommendation algorithm

Each teacher explanation receives a transparent 100-point score:

| Signal | Weight |
| --- | ---: |
| Subject match | 30% |
| Topic match | 25% |
| Difficulty match | 20% |
| Student academic-level match | 10% |
| Content rating | 10% |
| Completion/engagement | 5% |

The learner's weakness score determines the recommended content level: `>=60` beginner, `35–59` intermediate, and `<35` advanced. Returned recommendations include the source performance score and an explanation of the match.

## AI boundary

`app/services/text_engine.py` is deliberately an inspectable local fallback. It performs keyword-based summarisation, local paraphrasing, question scaffolding, and a clearly labelled heuristic AI-writing estimate. It does not claim authorship certainty. Replace these methods with server-side OpenAI or Hugging Face calls using environment variables; no provider key appears in the frontend.
