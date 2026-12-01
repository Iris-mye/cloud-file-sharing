CREATE TABLE IF NOT EXISTS `user` (
    `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '用户主键',
    `username` VARCHAR(50) NOT NULL COMMENT '登录账号',
    `password` VARCHAR(60) NOT NULL COMMENT 'BCrypt密码哈希',
    `department` VARCHAR(50) NOT NULL COMMENT '部门基础属性',
    `rank` VARCHAR(50) NOT NULL COMMENT '职级基础属性',
    `role` VARCHAR(50) NOT NULL COMMENT '角色基础属性',
    `abe_private_key` LONGBLOB NULL COMMENT 'Charm-Crypto CP-ABE 用户私钥 sk',
    `is_enabled` BOOLEAN NOT NULL DEFAULT TRUE COMMENT '账号启用状态',
    `system_role` VARCHAR(10) NOT NULL DEFAULT 'USER' COMMENT '系统权限角色 USER/ADMIN',
    `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_user_username` (`username`)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_0900_ai_ci
  COMMENT='用户表';
