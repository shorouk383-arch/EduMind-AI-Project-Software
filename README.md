\# EduMind AI

\### AI-Powered Educational Platform



\## Overview



EduMind AI is an intelligent educational web platform designed to enhance the learning experience for students and teachers through AI-powered tools.



The platform helps users organize their learning materials, analyze educational documents, generate quizzes, and improve their writing through AI-assisted paraphrasing.



It aims to make learning more interactive, accessible, and efficient.



\## Key Features



\- \*\*Document Management:\*\* Upload and manage educational materials.

\- \*\*AI Text Analysis:\*\* Generate summaries, key points, keywords, explanations, and study questions from uploaded content.

\- \*\*Smart Quiz Generation:\*\* Create quizzes based on learning materials with different question types and difficulty levels.

\- \*\*AI Paraphrasing:\*\* Rewrite text in Arabic and English using a locally hosted Ollama AI model.

\- \*\*Student \& Teacher Roles:\*\* Provide role-based learning experiences.

\- \*\*Dashboard:\*\* Track learning materials, saved quizzes, and activity.

\- \*\*Learning History:\*\* Access previously saved learning content.

\- \*\*Responsive Design:\*\* Accessible interface across desktop, tablet, and mobile devices.

\- \*\*Arabic RTL Support:\*\* Support for right-to-left Arabic content.



\## Technology Stack



\*\*Frontend\*\*

\- React.js

\- Vite

\- Tailwind CSS

\- Axios

\- React Router



\*\*Backend\*\*

\- Python

\- Flask

\- REST API

\- Flask-JWT-Extended

\- SQLAlchemy



\*\*Database\*\*

\- SQLite (local development fallback)

\- PostgreSQL



\*\*AI Integration\*\*

\- Ollama

\- Qwen 3.5:4B



\*\*Document Processing\*\*

\- PyPDF

\- Python-docx



\## Project Structure



```text

EduMind-AI/

│

├── backend/

│   ├── app/

│   │   ├── routes/

│   │   ├── services/

│   │   ├── models.py

│   │   └── config.py

│   ├── migrations/

│   ├── tests/

│   └── wsgi.py

│

├── frontend/

│   ├── src/

│   │   ├── components/

│   │   ├── pages/

│   │   └── services/

│   └── package.json

│

├── database/

├── docs/

├── docker-compose.yml

├── .env.example

└── README.md

```



\## Installation \& Setup



\### Prerequisites



\- Python

\- Node.js and npm

\- Ollama



\### 1. Clone the Repository



```bash

git clone https://github.com/shorouk383-arch/EduMind-AI-Project-Software.git

cd EduMind-AI-Project-Software

```



\### 2. Backend Setup



```powershell

py -3.12 -m venv .venv

.\\.venv\\Scripts\\Activate.ps1

pip install -r backend\\requirements.txt

```



\### 3. Setup the AI Model



Install Ollama and download the required model:



```bash

ollama pull qwen3.5:4b

```



Make sure Ollama is running locally.



\### 4. Run the Backend



```powershell

cd backend

python -m flask --app wsgi run --host 127.0.0.1 --port 5000

```



Backend URL:



`http://127.0.0.1:5000`



\### 5. Run the Frontend



Open another terminal:



```powershell

cd frontend

npm install

npm run dev

```



Frontend URL:



`http://localhost:5173`



\## Database Configuration



The application supports SQLite for local development and PostgreSQL through environment configuration.



PostgreSQL can also be started using the provided Docker Compose configuration.



For database configuration, refer to `.env.example`. Replace all placeholder secrets and passwords before use.



\## AI Integration



EduMind AI integrates with Ollama through its local API.



The default paraphrasing model is:



`qwen3.5:4b`



This allows the paraphrasing functionality to run locally without requiring a paid OpenAI API key.



\## Security



\- Environment secrets are excluded from version control.

\- Authentication uses JWT.

\- Role-based access controls are implemented.

\- Local AI communication uses a loopback address.



\## Project Purpose



EduMind AI was developed as a Computer Science graduation project to explore how Artificial Intelligence can support modern education and improve the interaction between students, teachers, and educational content.



\---



\*\*EduMind AI – Making Learning Smarter with AI.\*\*

