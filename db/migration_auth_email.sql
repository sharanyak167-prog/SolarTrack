-- Migration for existing SolarTrack MySQL databases (solar_monitor)
-- Adds user email support and single-use password_reset_tokens table.

USE solar_monitor;

ALTER TABLE users
  ADD COLUMN email VARCHAR(255) NULL AFTER username,
  ADD UNIQUE INDEX idx_users_email (email);

CREATE TABLE IF NOT EXISTS password_reset_tokens (
  id          INT AUTO_INCREMENT PRIMARY KEY,
  user_id     INT NOT NULL,
  token_hash  VARCHAR(64) NOT NULL UNIQUE,
  expires_at  DATETIME NOT NULL,
  used_at     DATETIME NULL,
  created_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  INDEX idx_prt_user (user_id),
  INDEX idx_prt_hash (token_hash)
) ENGINE=InnoDB;
