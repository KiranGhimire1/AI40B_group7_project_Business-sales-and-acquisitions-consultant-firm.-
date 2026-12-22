-- BIZZANALATICS additional features | MySQL Server 8.0
-- Open this script in MySQL Workbench 8.0 CE and execute against the configured app schema.
CREATE TABLE IF NOT EXISTS payments (
 id BIGINT AUTO_INCREMENT PRIMARY KEY, user_id INT NOT NULL,
 reference_code VARCHAR(40) NOT NULL UNIQUE, description VARCHAR(180) NOT NULL,
 amount DECIMAL(12,2) NOT NULL, currency CHAR(3) NOT NULL DEFAULT 'NPR',
 provider VARCHAR(30) NOT NULL DEFAULT 'manual',
 status ENUM('pending','paid','failed','refunded') NOT NULL DEFAULT 'pending',
 gateway_reference VARCHAR(120) NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 paid_at DATETIME NULL, INDEX idx_payment_user(user_id,created_at)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS diligence_cases (
 id BIGINT AUTO_INCREMENT PRIMARY KEY, listing_id INT NOT NULL, buyer_id INT NOT NULL,
 seller_id INT NULL, title VARCHAR(180) NOT NULL,
 status ENUM('in_progress','submitted','approved','needs_changes') NOT NULL DEFAULT 'in_progress',
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 UNIQUE KEY uq_diligence_pair(listing_id,buyer_id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS diligence_items (
 id BIGINT AUTO_INCREMENT PRIMARY KEY, case_id BIGINT NOT NULL,
 category ENUM('financial','legal','operational') NOT NULL,
 item_title VARCHAR(180) NOT NULL, guidance VARCHAR(500) NOT NULL DEFAULT '',
 is_complete TINYINT(1) NOT NULL DEFAULT 0, evidence_path VARCHAR(255) NULL,
 reviewer_note VARCHAR(500) NULL, reviewed_by INT NULL, reviewed_at DATETIME NULL,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 CONSTRAINT fk_diligence_item_case FOREIGN KEY(case_id) REFERENCES diligence_cases(id) ON DELETE CASCADE,
 INDEX idx_diligence_case(case_id,category)
) ENGINE=InnoDB;
