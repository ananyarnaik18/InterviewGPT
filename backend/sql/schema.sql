-- InterviewGPT MySQL 8.0 Database Schema
-- 9 core relational tables with indexes, foreign keys, and timestamps.

CREATE DATABASE IF NOT EXISTS interviewgpt
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE interviewgpt;

-- 1. users
CREATE TABLE IF NOT EXISTS users (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  email VARCHAR(255) NOT NULL,
  full_name VARCHAR(150) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_users_email (email)
) ENGINE=InnoDB;

-- 2. candidate_profiles
CREATE TABLE IF NOT EXISTS candidate_profiles (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  user_id BIGINT NOT NULL,
  headline VARCHAR(255) NULL,
  current_role_title VARCHAR(150) NULL,
  target_role VARCHAR(150) NULL,
  years_of_experience DECIMAL(4,1) NOT NULL DEFAULT 0.0,
  preferred_difficulty ENUM('Easy', 'Medium', 'Difficult') NOT NULL DEFAULT 'Medium',
  skills_json JSON NULL,
  bio TEXT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_candidate_profiles_user_id (user_id),
  CONSTRAINT fk_profiles_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 3. uploaded_resumes
CREATE TABLE IF NOT EXISTS uploaded_resumes (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  user_id BIGINT NOT NULL,
  original_filename VARCHAR(255) NOT NULL,
  stored_filename VARCHAR(255) NOT NULL,
  file_path VARCHAR(500) NOT NULL,
  file_extension VARCHAR(16) NOT NULL,
  file_size_bytes BIGINT NOT NULL,
  mime_type VARCHAR(120) NOT NULL,
  extracted_text LONGTEXT NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_resumes_user_id (user_id),
  CONSTRAINT fk_resumes_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 4. resume_analyses
CREATE TABLE IF NOT EXISTS resume_analyses (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  resume_id BIGINT NOT NULL,
  user_id BIGINT NOT NULL,
  target_role VARCHAR(150) NOT NULL,
  years_of_experience DECIMAL(4,1) NOT NULL DEFAULT 0.0,
  extracted_data_json JSON NOT NULL,
  category_scores_json JSON NOT NULL,
  overall_score INT NOT NULL,
  grade VARCHAR(50) NOT NULL,
  strong_points_json JSON NOT NULL,
  missing_info_json JSON NOT NULL,
  weak_areas_json JSON NOT NULL,
  skills_identified_json JSON NOT NULL,
  projects_identified_json JSON NOT NULL,
  suggestions_json JSON NOT NULL,
  recommended_skills_json JSON NOT NULL,
  assessment_disclaimer VARCHAR(255) NOT NULL DEFAULT 'AI-generated resume assessment (not an employer ATS score).',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_analyses_resume_id (resume_id),
  INDEX idx_analyses_user_id (user_id),
  CONSTRAINT fk_analyses_resume FOREIGN KEY (resume_id) REFERENCES uploaded_resumes(id) ON DELETE CASCADE,
  CONSTRAINT fk_analyses_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 5. interview_sessions
CREATE TABLE IF NOT EXISTS interview_sessions (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  user_id BIGINT NOT NULL,
  resume_id BIGINT NULL,
  resume_analysis_id BIGINT NULL,
  target_role VARCHAR(150) NOT NULL,
  years_of_experience DECIMAL(4,1) NOT NULL DEFAULT 0.0,
  difficulty ENUM('Easy', 'Medium', 'Difficult') NOT NULL DEFAULT 'Medium',
  total_questions INT NOT NULL DEFAULT 10,
  current_question_number INT NOT NULL DEFAULT 1,
  status ENUM('in_progress', 'completed', 'ended_early') NOT NULL DEFAULT 'in_progress',
  voice_mode_enabled BOOLEAN NOT NULL DEFAULT FALSE,
  started_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  completed_at DATETIME NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_sessions_user_id (user_id),
  INDEX idx_sessions_status (status),
  CONSTRAINT fk_sessions_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_sessions_resume FOREIGN KEY (resume_id) REFERENCES uploaded_resumes(id) ON DELETE SET NULL,
  CONSTRAINT fk_sessions_analysis FOREIGN KEY (resume_analysis_id) REFERENCES resume_analyses(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- 6. interview_questions
CREATE TABLE IF NOT EXISTS interview_questions (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  session_id BIGINT NOT NULL,
  question_number INT NOT NULL,
  question_text TEXT NOT NULL,
  question_type ENUM('technical', 'project', 'hr', 'follow_up') NOT NULL DEFAULT 'technical',
  topic VARCHAR(150) NOT NULL,
  difficulty_level ENUM('Easy', 'Medium', 'Difficult') NOT NULL DEFAULT 'Medium',
  is_follow_up BOOLEAN NOT NULL DEFAULT FALSE,
  parent_question_id BIGINT NULL,
  rationale TEXT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_session_question_num (session_id, question_number),
  INDEX idx_questions_session_id (session_id),
  CONSTRAINT fk_questions_session FOREIGN KEY (session_id) REFERENCES interview_sessions(id) ON DELETE CASCADE,
  CONSTRAINT fk_questions_parent FOREIGN KEY (parent_question_id) REFERENCES interview_questions(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- 7. interview_answers
CREATE TABLE IF NOT EXISTS interview_answers (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  question_id BIGINT NOT NULL,
  session_id BIGINT NOT NULL,
  user_id BIGINT NOT NULL,
  answer_text LONGTEXT NOT NULL,
  answer_mode ENUM('text', 'voice') NOT NULL DEFAULT 'text',
  submitted_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_answers_question_id (question_id),
  INDEX idx_answers_session_id (session_id),
  INDEX idx_answers_user_id (user_id),
  CONSTRAINT fk_answers_question FOREIGN KEY (question_id) REFERENCES interview_questions(id) ON DELETE CASCADE,
  CONSTRAINT fk_answers_session FOREIGN KEY (session_id) REFERENCES interview_sessions(id) ON DELETE CASCADE,
  CONSTRAINT fk_answers_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 8. answer_evaluations
CREATE TABLE IF NOT EXISTS answer_evaluations (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  answer_id BIGINT NOT NULL,
  session_id BIGINT NOT NULL,
  technical_accuracy_score INT NOT NULL,
  conceptual_understanding_score INT NOT NULL,
  explanation_clarity_score INT NOT NULL,
  relevance_completeness_score INT NOT NULL,
  total_score INT NOT NULL,
  grade VARCHAR(50) NOT NULL,
  feedback_summary TEXT NOT NULL,
  what_went_well_json JSON NOT NULL,
  what_was_missing_json JSON NOT NULL,
  incorrect_info_json JSON NOT NULL,
  correct_explanation TEXT NOT NULL,
  improvement_suggestions_json JSON NOT NULL,
  better_answer_example TEXT NOT NULL,
  next_action_hint ENUM('increase_difficulty', 'maintain', 'simplify', 'follow_up') NOT NULL DEFAULT 'maintain',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_evals_answer_id (answer_id),
  INDEX idx_evals_session_id (session_id),
  CONSTRAINT fk_evals_answer FOREIGN KEY (answer_id) REFERENCES interview_answers(id) ON DELETE CASCADE,
  CONSTRAINT fk_evals_session FOREIGN KEY (session_id) REFERENCES interview_sessions(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 9. interview_reports
CREATE TABLE IF NOT EXISTS interview_reports (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  session_id BIGINT NOT NULL,
  user_id BIGINT NOT NULL,
  resume_score_snapshot INT NULL,
  interview_score DECIMAL(5,2) NOT NULL,
  overall_grade VARCHAR(50) NOT NULL,
  breakdown_json JSON NOT NULL,
  strengths_json JSON NOT NULL,
  weaknesses_json JSON NOT NULL,
  improvement_plan_json JSON NOT NULL,
  summary_notes TEXT NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_reports_session_id (session_id),
  INDEX idx_reports_user_id (user_id),
  CONSTRAINT fk_reports_session FOREIGN KEY (session_id) REFERENCES interview_sessions(id) ON DELETE CASCADE,
  CONSTRAINT fk_reports_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;
