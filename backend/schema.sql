CREATE DATABASE IF NOT EXISTS tf_demo CHARACTER SET utf8mb4;
USE tf_demo;

CREATE TABLE IF NOT EXISTS tf_frames (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '自增主键',
    frame_id INT DEFAULT NULL COMMENT 'TinyFrame 帧ID',
    frame_type INT DEFAULT NULL COMMENT 'TinyFrame 类型字段',
    payload_len INT DEFAULT NULL COMMENT '负载长度',
    payload LONGBLOB DEFAULT NULL COMMENT '负载二进制数据',
    raw_hex VARCHAR(256) DEFAULT NULL COMMENT '原始帧十六进制字符串',
    header_checksum INT DEFAULT NULL COMMENT '头部校验和',
    payload_checksum INT DEFAULT NULL COMMENT '负载校验和',
    presence TINYINT DEFAULT NULL COMMENT '是否有人检测',
    respiration_bpm INT DEFAULT NULL COMMENT '呼吸频率(bpm)',
    heart_rate_bpm INT DEFAULT NULL COMMENT '心率(bpm)',
    distance_min_cm INT DEFAULT NULL COMMENT '最小距离(cm)',
    distance_max_cm INT DEFAULT NULL COMMENT '最大距离(cm)',
    motion_level INT DEFAULT NULL COMMENT '体动等级',
    amplitude INT DEFAULT NULL COMMENT '体动幅度',
    reserved VARCHAR(32) DEFAULT NULL COMMENT '预留字段',
    source VARCHAR(64) NOT NULL DEFAULT 'local' COMMENT '数据来源',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    KEY idx_frame_id (frame_id),
    KEY idx_frame_type (frame_type),
    KEY idx_created_at (created_at),
    KEY idx_presence_created (presence, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='TinyFrame 生命体征帧数据表';
