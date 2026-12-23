-- ============================================================
-- Bizz Analytics - MySQL 8.0 schema (run in MySQL Workbench 8.0 CE)
-- Run the whole file: File > Open SQL Script > Execute (lightning bolt)
-- ============================================================

CREATE DATABASE IF NOT EXISTS bizz_analytics
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE bizz_analytics;

-- ---------------------------------------------------------------
-- users: one row per account (US-03 Profile Management)
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
