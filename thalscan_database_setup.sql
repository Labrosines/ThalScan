CREATE DATABASE IF NOT EXISTS thalscan_db_v2
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE thalscan_db_v2;

CREATE TABLE IF NOT EXISTS reference_genes (
  reference_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  gene_symbol VARCHAR(20) NOT NULL,
  accession_version VARCHAR(30) NOT NULL,
  sequence_start INT UNSIGNED NOT NULL,
  sequence_end INT UNSIGNED NOT NULL,
  reference_sequence LONGTEXT NOT NULL,
  target_position SMALLINT UNSIGNED NOT NULL,
  reference_base CHAR(1) NOT NULL,
  alternate_base CHAR(1) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (reference_id),
  UNIQUE KEY uq_reference_region
    (accession_version, sequence_start, sequence_end)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS patient_sequences (
  patient_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  sample_code VARCHAR(50) NOT NULL,
  blood_group ENUM('A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-') NULL,
  raw_sequence LONGTEXT NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (patient_id),
  UNIQUE KEY uq_patient_sequences_sample_code (sample_code)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS scan_results (
  scan_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  patient_id BIGINT UNSIGNED NOT NULL,
  reference_id BIGINT UNSIGNED NOT NULL,
  scanned_sequence LONGTEXT NOT NULL,
  target_position SMALLINT UNSIGNED NOT NULL,
  detected_nucleotide CHAR(1) NOT NULL,
  status VARCHAR(40) NOT NULL,
  scanned_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (scan_id),
  KEY ix_scan_results_patient_time (patient_id, scanned_at),
  KEY ix_scan_results_reference (reference_id),
  CONSTRAINT fk_scan_results_patient_sequence
    FOREIGN KEY (patient_id)
    REFERENCES patient_sequences (patient_id)
    ON UPDATE CASCADE
    ON DELETE RESTRICT,
  CONSTRAINT fk_scan_results_reference_gene
    FOREIGN KEY (reference_id)
    REFERENCES reference_genes (reference_id)
    ON UPDATE CASCADE
    ON DELETE RESTRICT
) ENGINE=InnoDB;

INSERT IGNORE INTO reference_genes
  (gene_symbol, accession_version, sequence_start, sequence_end,
   reference_sequence, target_position, reference_base, alternate_base)
VALUES
  ('HBB', 'NG_000007.3', 70595, 70768,
   'ATGGTGCATCTGACTCCTGAGGAGAAGTCTGCCGTTACTGCCCTGTGGGGCAAGGTGAACGTGGATGAAGTTGGTGGTGAGGCCCTGGGCAGGTTGGTATCAAGGTTACAAGACAGGTTTAAGGAGACCAATAGAAACTGGGCATGTGGAGACAGAGAAGACTCTTGGGTTTCT',
   97, 'G', 'C');

-- Artificial hospital-style sample codes for the project.
-- Samples 001/003 and 002/004 reuse the two sequences from the repository.
SET @seq_1 =
  'ATGGTGCATCTGACTCCTGAGGAGAAGTCTGCCGTTACTGCCCTGTGGGGCAAGGTGAACGTGGATGAAGTTGGTGGTGAGGCCCTGGGCAGGTTGGTATCAAGGTTACAAGACAGGTTTAAGGAGACCAATAGAAACTGGGCATGTGGAGACAGAGAAGACTCTTGGGTTTCT';

SET @seq_2 =
  'ATGGTGCATCTGACTCCTGAGGAGAAGTCTGCCGTTACTGCCCTGTGGGGCAAGGTGAACGTGGATGAAGTTGGTGGTGAGGCCCTGGGCAGGTTGCTATCAAGGTTACAAGACAGGTTTAAGGAGACCAATAGAAACTGGGCATGTGGAGACAGAGAAGACTCTTGGGTTTCT';

INSERT INTO patient_sequences (sample_code, blood_group, raw_sequence)
VALUES
  ('HOSP-PT-001', NULL, @seq_1),
  ('HOSP-PT-002', NULL, @seq_2),
  ('HOSP-PT-003', NULL, @seq_1),
  ('HOSP-PT-004', NULL, @seq_2);

CREATE OR REPLACE VIEW scan_result_details AS
SELECT
  sr.scan_id,
  ps.patient_id,
  ps.sample_code,
  ps.blood_group,
  rg.gene_symbol,
  rg.accession_version,
  sr.scanned_sequence,
  sr.target_position,
  sr.detected_nucleotide,
  sr.status,
  DATE(sr.scanned_at) AS test_date,
  DAYNAME(sr.scanned_at) AS test_day,
  TIME(sr.scanned_at) AS test_time
FROM scan_results AS sr
JOIN patient_sequences AS ps
  ON ps.patient_id = sr.patient_id
JOIN reference_genes AS rg
  ON rg.reference_id = sr.reference_id;

SHOW TABLES;

SELECT patient_id, sample_code, CHAR_LENGTH(raw_sequence) AS sequence_length
FROM patient_sequences
ORDER BY patient_id;

SELECT *
FROM scan_result_details;
