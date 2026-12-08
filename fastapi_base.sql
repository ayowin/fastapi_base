-- fastapi_base 数据库初始化脚本
-- 要求 MySQL 5.7+ / 8.0
-- 表引擎 InnoDB（支持事务、行锁、崩溃恢复），字符集 utf8mb4

-- 保证导入时客户端连接按 utf8mb4 解析，避免中文乱码
SET NAMES utf8mb4;

CREATE DATABASE IF NOT EXISTS `fastapi_base`
  DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- 库已存在时也统一字符集（CREATE DATABASE IF NOT EXISTS 不会改已有库）
ALTER DATABASE `fastapi_base`
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE `fastapi_base`;

DROP TABLE IF EXISTS `user`;

CREATE TABLE `user` (
  `id` int NOT NULL AUTO_INCREMENT,
  `username` varchar(50) NOT NULL,
  `password` varchar(255) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO `user` (`username`, `password`) VALUES ('root', '123456');
