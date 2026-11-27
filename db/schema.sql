-- Skema database SIE (MySQL 8). Sesuai ERD Minggu 9 (8 tabel), dengan beberapa kolom tambahan.
CREATE DATABASE IF NOT EXISTS sie CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE sie;

DROP TABLE IF EXISTS intelligence_note;
DROP TABLE IF EXISTS analysis_result;
DROP TABLE IF EXISTS log_validasi;
DROP TABLE IF EXISTS market_data;
DROP TABLE IF EXISTS economic_indicator;
DROP TABLE IF EXISTS competitor;
DROP TABLE IF EXISTS wilayah;
DROP TABLE IF EXISTS dataset;

CREATE TABLE dataset (
  id_dataset     INT PRIMARY KEY,
  nama_dataset   VARCHAR(120) NOT NULL,
  sumber         VARCHAR(200) NOT NULL,
  url            VARCHAR(300),
  periode_awal   DATE,
  periode_akhir  DATE,
  tanggal_akses  DATE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE wilayah (
  id_wilayah     INT PRIMARY KEY,
  nama_provinsi  VARCHAR(60) NOT NULL UNIQUE,   -- huruf kecil; 'indonesia' = nasional
  kode_bps       VARCHAR(10)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE competitor (
  id_kompetitor    INT PRIMARY KEY,
  nama_platform    VARCHAR(80) NOT NULL,
  jenis_layanan    VARCHAR(300),
  skema_harga      VARCHAR(300),
  proksi_kunjungan VARCHAR(200),
  jangkauan        VARCHAR(300)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE economic_indicator (
  id             INT AUTO_INCREMENT PRIMARY KEY,
  id_dataset     INT NOT NULL,
  id_wilayah     INT NOT NULL,
  nama_indikator VARCHAR(60) NOT NULL,
  kelompok       VARCHAR(40),
  nilai          DECIMAL(20,4) NULL,            -- NULL = data kosong (tidak diisi 0)
  satuan         VARCHAR(20),
  periode        DATE NOT NULL,
  FOREIGN KEY (id_dataset) REFERENCES dataset(id_dataset),
  FOREIGN KEY (id_wilayah) REFERENCES wilayah(id_wilayah),
  INDEX idx_ind (nama_indikator, periode)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE market_data (
  id               INT AUTO_INCREMENT PRIMARY KEY,
  id_dataset       INT NOT NULL,
  id_kompetitor    INT,
  periode          VARCHAR(10) NOT NULL,        -- TW I .. TW IV
  jumlah_lowongan  INT,
  jumlah_pencari   INT,
  FOREIGN KEY (id_dataset) REFERENCES dataset(id_dataset),
  FOREIGN KEY (id_kompetitor) REFERENCES competitor(id_kompetitor)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE log_validasi (
  id                   INT AUTO_INCREMENT PRIMARY KEY,
  id_dataset           INT NOT NULL,
  status               VARCHAR(20),
  jumlah_nilai_kosong  INT,
  catatan              VARCHAR(300),
  waktu                DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (id_dataset) REFERENCES dataset(id_dataset)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE analysis_result (
  id                INT AUTO_INCREMENT PRIMARY KEY,
  id_dataset        INT,
  jenis_analisis    VARCHAR(120) NOT NULL,
  spesifikasi       VARCHAR(60),
  koefisien         DECIMAL(12,5),
  galat_baku        DECIMAL(12,5),
  p_value           DECIMAL(12,5),
  jumlah_observasi  INT,
  jumlah_provinsi   INT,
  tanggal           DATE,
  FOREIGN KEY (id_dataset) REFERENCES dataset(id_dataset)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE intelligence_note (
  id                INT AUTO_INCREMENT PRIMARY KEY,
  id_analisis       INT,
  topik             VARCHAR(30),
  insight           VARCHAR(600) NOT NULL,
  rekomendasi       VARCHAR(600),
  tingkat_keyakinan VARCHAR(10),
  keterbatasan      VARCHAR(400),
  prioritas         VARCHAR(10),
  FOREIGN KEY (id_analisis) REFERENCES analysis_result(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
