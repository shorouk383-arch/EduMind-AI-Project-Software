-- EduMind AI PostgreSQL schema. Flask-Migrate generates operational migrations;
-- this file documents the production-ready relational design for review/deployment.
CREATE TABLE IF NOT EXISTS users (
  id SERIAL PRIMARY KEY, name VARCHAR(120) NOT NULL, email VARCHAR(255) UNIQUE NOT NULL,
  password_hash VARCHAR(255) NOT NULL, role VARCHAR(20) NOT NULL DEFAULT 'student',
  academic_level VARCHAR(80) NOT NULL DEFAULT 'Undergraduate', created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS subjects (id SERIAL PRIMARY KEY, name VARCHAR(120) UNIQUE NOT NULL, description VARCHAR(500) NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS topics (
  id SERIAL PRIMARY KEY, subject_id INTEGER NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
  name VARCHAR(160) NOT NULL, description VARCHAR(500) NOT NULL DEFAULT '', UNIQUE(subject_id, name)
);
CREATE TABLE IF NOT EXISTS teacher_profiles (
  id SERIAL PRIMARY KEY, user_id INTEGER UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  biography TEXT NOT NULL DEFAULT '', qualifications VARCHAR(500) NOT NULL DEFAULT '', experience_years INTEGER NOT NULL DEFAULT 0,
  profile_image_url VARCHAR(500), rating REAL NOT NULL DEFAULT 0, rating_count INTEGER NOT NULL DEFAULT 0,
  is_approved BOOLEAN NOT NULL DEFAULT FALSE, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS teacher_expertise (
  id SERIAL PRIMARY KEY, teacher_id INTEGER NOT NULL REFERENCES teacher_profiles(id) ON DELETE CASCADE,
  subject_id INTEGER NOT NULL REFERENCES subjects(id) ON DELETE CASCADE, topic_id INTEGER REFERENCES topics(id) ON DELETE SET NULL,
  UNIQUE(teacher_id, subject_id, topic_id)
);
CREATE TABLE IF NOT EXISTS teacher_explanations (
  id SERIAL PRIMARY KEY, teacher_id INTEGER NOT NULL REFERENCES teacher_profiles(id) ON DELETE CASCADE,
  subject_id INTEGER NOT NULL REFERENCES subjects(id), topic_id INTEGER REFERENCES topics(id) ON DELETE SET NULL,
  title VARCHAR(250) NOT NULL, description TEXT NOT NULL DEFAULT '', difficulty_level VARCHAR(20) NOT NULL,
  target_student_level VARCHAR(80) NOT NULL, content_type VARCHAR(30) NOT NULL, media_url VARCHAR(500), material_url VARCHAR(500),
  thumbnail_url VARCHAR(500), keywords VARCHAR(500) NOT NULL DEFAULT '', duration_minutes INTEGER NOT NULL DEFAULT 0,
  rating REAL NOT NULL DEFAULT 0, view_count INTEGER NOT NULL DEFAULT 0, completion_rate REAL NOT NULL DEFAULT 0,
  is_published BOOLEAN NOT NULL DEFAULT TRUE, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS documents (
  id SERIAL PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, filename VARCHAR(255) NOT NULL,
  storage_url VARCHAR(500), file_type VARCHAR(20) NOT NULL, extracted_text TEXT NOT NULL,
  subject_id INTEGER REFERENCES subjects(id) ON DELETE SET NULL, topic_id INTEGER REFERENCES topics(id) ON DELETE SET NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS analysis_results (
  id SERIAL PRIMARY KEY, document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE, ai_probability REAL NOT NULL,
  human_probability REAL NOT NULL, summary TEXT NOT NULL, key_points_json JSONB NOT NULL DEFAULT '[]', keywords_json JSONB NOT NULL DEFAULT '[]', created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS study_questions (
  id SERIAL PRIMARY KEY, document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE, topic_id INTEGER REFERENCES topics(id) ON DELETE SET NULL,
  question TEXT NOT NULL, question_type VARCHAR(30) NOT NULL, options_json JSONB NOT NULL DEFAULT '[]', correct_answer TEXT NOT NULL, explanation TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS student_answers (
  id SERIAL PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, question_id INTEGER NOT NULL REFERENCES study_questions(id) ON DELETE CASCADE,
  answer TEXT NOT NULL, is_correct BOOLEAN NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS learning_profiles (
  id SERIAL PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, subject_id INTEGER NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
  topic_id INTEGER NOT NULL REFERENCES topics(id) ON DELETE CASCADE, performance_score REAL NOT NULL DEFAULT 0, weakness_score REAL NOT NULL DEFAULT 100,
  attempts INTEGER NOT NULL DEFAULT 0, explanation_requests INTEGER NOT NULL DEFAULT 0, updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), UNIQUE(user_id, subject_id, topic_id)
);
CREATE TABLE IF NOT EXISTS teacher_recommendations (
  id SERIAL PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, teacher_id INTEGER NOT NULL REFERENCES teacher_profiles(id) ON DELETE CASCADE,
  explanation_id INTEGER NOT NULL REFERENCES teacher_explanations(id) ON DELETE CASCADE, learning_profile_id INTEGER REFERENCES learning_profiles(id) ON DELETE SET NULL,
  recommendation_score REAL NOT NULL, recommendation_reason TEXT NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS learning_history (
  id SERIAL PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, explanation_id INTEGER REFERENCES teacher_explanations(id) ON DELETE CASCADE,
  content_type VARCHAR(30) NOT NULL, completion_percentage REAL NOT NULL DEFAULT 0, viewed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS saved_content (
  id SERIAL PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, explanation_id INTEGER NOT NULL REFERENCES teacher_explanations(id) ON DELETE CASCADE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), UNIQUE(user_id, explanation_id)
);
CREATE INDEX IF NOT EXISTS idx_documents_user ON documents(user_id);
CREATE INDEX IF NOT EXISTS idx_profiles_user ON learning_profiles(user_id);
CREATE INDEX IF NOT EXISTS idx_explanations_subject_topic ON teacher_explanations(subject_id, topic_id);
