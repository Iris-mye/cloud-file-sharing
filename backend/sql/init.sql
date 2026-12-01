-- MySQL dump 10.13  Distrib 8.0.46, for Linux (aarch64)
--
-- Host: localhost    Database: cpabe_files
-- ------------------------------------------------------
-- Server version	8.0.46

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Table structure for table `alembic_version`
--

DROP TABLE IF EXISTS `alembic_version`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `alembic_version` (
  `version_num` varchar(32) NOT NULL,
  PRIMARY KEY (`version_num`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `alembic_version`
--

LOCK TABLES `alembic_version` WRITE;
/*!40000 ALTER TABLE `alembic_version` DISABLE KEYS */;
INSERT INTO `alembic_version` (`version_num`) VALUES ('20261103_10');
/*!40000 ALTER TABLE `alembic_version` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `attr_revoke`
--

DROP TABLE IF EXISTS `attr_revoke`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `attr_revoke` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `uid` bigint NOT NULL,
  `attr_key` varchar(32) NOT NULL,
  `attr_value` varchar(50) NOT NULL,
  `revoke_time` datetime NOT NULL DEFAULT (now()),
  `revoke_admin_id` bigint NOT NULL,
  `client_ip` varchar(45) DEFAULT NULL,
  `is_revoked` tinyint(1) NOT NULL DEFAULT '1',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_attr_revoke_pair` (`uid`,`attr_key`,`attr_value`),
  KEY `idx_attr_revoke_uid_is_revoked` (`uid`,`is_revoked`),
  CONSTRAINT `attr_revoke_ibfk_1` FOREIGN KEY (`uid`) REFERENCES `user` (`id`) ON DELETE CASCADE,
  CONSTRAINT `ck_attr_revoke_key` CHECK ((`attr_key` in (_latin1'proj',_latin1'secret')))
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `attr_revoke`
--

LOCK TABLES `attr_revoke` WRITE;
/*!40000 ALTER TABLE `attr_revoke` DISABLE KEYS */;
/*!40000 ALTER TABLE `attr_revoke` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `file`
--

DROP TABLE IF EXISTS `file`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `file` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `file_name` varchar(255) NOT NULL,
  `minio_object_name` varchar(512) NOT NULL,
  `minio_bucket` varchar(100) NOT NULL,
  `cipher_aes_key` blob NOT NULL,
  `access_policy` text NOT NULL,
  `file_size` bigint NOT NULL DEFAULT '0',
  `is_public` tinyint(1) NOT NULL DEFAULT '0',
  `upload_uid` bigint NOT NULL,
  `upload_time` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `idx_file_upload_time` (`upload_time`),
  KEY `idx_file_upload_uid` (`upload_uid`),
  CONSTRAINT `file_ibfk_1` FOREIGN KEY (`upload_uid`) REFERENCES `user` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `file`
--

LOCK TABLES `file` WRITE;
/*!40000 ALTER TABLE `file` DISABLE KEYS */;
INSERT INTO `file` (`id`, `file_name`, `minio_object_name`, `minio_bucket`, `cipher_aes_key`, `access_policy`, `file_size`, `is_public`, `upload_uid`, `upload_time`) VALUES (2,'截屏2026-11-23 14.55.02.png','1/ac7df667ab844c9aaac42155c5a86758.bin','cloud-file-sharing',_binary '{\"mode\":\"mock\",\"access_policy\":\"( RANK_D49DB57E1D128F354F2668F5 ) and ( ROLE_43365D30720D0DDDBCA9BD32 )\",\"aes_key\":\"2CnCBVU0Vj2aepfD5HEBgIVbJUAsZMLNc21iT+zaHx8=\"}','(rank:经理) AND (role:系统管理员)',169938,0,1,'2026-11-24 14:43:03'),(3,'基于CP-ABE的云端文件共享系统两阶段实施方案.docx','2/b99bd0929f814fc980f6420d2a134128.bin','cloud-file-sharing',_binary '{\"mode\":\"mock\",\"access_policy\":\"( DEPARTMENT_2C9CAABAEB5AB1AC187E0BA9 ) and ( RANK_46F90CA4EE4D26A3C6779070 ) and ( ROLE_3AA9B28B7E7EFDAE589F41B6 )\",\"aes_key\":\"JEc5vqp+scvy+XEzyIEHuzY971rtJ4IyyEjOn4bR1zg=\"}','(department:信息中心) AND (rank:总监) AND (role:项目成员)',46721,0,2,'2026-11-24 14:44:36');
/*!40000 ALTER TABLE `file` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `operation_log`
--

DROP TABLE IF EXISTS `operation_log`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `operation_log` (
  `log_id` bigint NOT NULL AUTO_INCREMENT,
  `user_id` bigint NOT NULL,
  `username` varchar(50) NOT NULL,
  `operation_type` varchar(32) NOT NULL,
  `target_id` bigint DEFAULT NULL,
  `operation_time` datetime NOT NULL DEFAULT (now()),
  `client_ip` varchar(45) DEFAULT NULL,
  `remark` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`log_id`),
  KEY `idx_operation_log_user_id` (`user_id`),
  KEY `idx_operation_log_operation_time` (`operation_time`)
) ENGINE=InnoDB AUTO_INCREMENT=61 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `operation_log`
--

LOCK TABLES `operation_log` WRITE;
/*!40000 ALTER TABLE `operation_log` DISABLE KEYS */;
INSERT INTO `operation_log` (`log_id`, `user_id`, `username`, `operation_type`, `target_id`, `operation_time`, `client_ip`, `remark`) VALUES (1,1,'admin','KEY_GENERATE',1,'2026-11-24 10:51:23','172.18.0.5','CP-ABE私钥签发'),(2,1,'admin','UPLOAD',1,'2026-11-24 14:42:38','127.0.0.1','上传文件：oss-upload-probe.txt'),(3,1,'admin','UPLOAD',2,'2026-11-24 14:43:03','172.18.0.5','上传文件：截屏2026-11-23 14.55.02.png'),(4,1,'admin','ADMIN_DELETE_FILE',1,'2026-11-24 14:43:24','172.18.0.5','管理员删除文件：oss-upload-probe.txt'),(5,2,'myeonyeee','KEY_GENERATE',2,'2026-11-24 14:44:03','172.18.0.5','CP-ABE私钥签发'),(6,2,'myeonyeee','UPLOAD',3,'2026-11-24 14:44:36','172.18.0.5','上传文件：基于CP-ABE的云端文件共享系统两阶段实施方案.docx'),(7,2,'myeonyeee','DOWNLOAD',3,'2026-11-24 14:44:38','172.18.0.5','下载文件：基于CP-ABE的云端文件共享系统两阶段实施方案.docx'),(8,1,'admin','KEY_GENERATE',1,'2026-11-24 14:45:32','172.18.0.5','CP-ABE私钥签发'),(9,1,'admin','ADMIN_EDIT_ATTR',1,'2026-11-24 14:45:32','172.18.0.5','部门：人事部；职级：经理'),(10,1,'admin','ADMIN_EDIT_EXTRA_ATTR',1,'2026-11-24 14:45:32','172.18.0.5','附加标签更新为 proj=自研A项目；secret=一级保密，已重新生成用户SK'),(11,1,'admin','KEY_GENERATE',2,'2026-11-24 14:45:44','172.18.0.5','CP-ABE私钥签发'),(12,1,'admin','ADMIN_EDIT_ATTR',2,'2026-11-24 14:45:44','172.18.0.5','部门：信息中心；职级：总监'),(13,1,'admin','ADMIN_EDIT_EXTRA_ATTR',2,'2026-11-24 14:45:44','172.18.0.5','附加标签更新为 proj=自研A项目；proj=自研B项目；proj=联合项目；secret=一级保密；secret=二级保密，已重新生成用户SK'),(14,1,'admin','ADMIN_DISABLE_USER',2,'2026-11-24 14:45:48','172.18.0.5','管理员禁用用户：myeonyeee'),(15,1,'admin','ADMIN_ENABLE_USER',2,'2026-11-24 14:45:51','172.18.0.5','管理员启用用户：myeonyeee'),(16,1,'admin','ADMIN_REVOKE_ATTR',2,'2026-11-24 14:46:05','172.18.0.5','撤销属性：proj=自研A项目'),(17,1,'admin','KEY_GENERATE',2,'2026-11-24 14:46:19','172.18.0.5','CP-ABE私钥签发'),(18,1,'admin','ADMIN_EDIT_ATTR',2,'2026-11-24 14:46:19','172.18.0.5','部门：信息中心；职级：总监'),(19,1,'admin','KEY_GENERATE',2,'2026-11-24 14:46:43','172.18.0.5','CP-ABE私钥签发'),(20,1,'admin','ADMIN_EDIT_ATTR',2,'2026-11-24 14:46:43','172.18.0.5','部门：信息中心；职级：总监'),(21,1,'admin','KEY_GENERATE',2,'2026-11-24 14:50:51','127.0.0.1','CP-ABE私钥签发'),(22,1,'admin','ADMIN_EDIT_ATTR',2,'2026-11-24 14:50:51','127.0.0.1','部门：信息中心；职级：总监'),(23,1,'admin','ADMIN_RESTORE_ATTR',2,'2026-11-24 14:50:51','127.0.0.1','分配附加属性时恢复：proj=自研A项目'),(24,1,'admin','ADMIN_EDIT_EXTRA_ATTR',2,'2026-11-24 14:50:51','127.0.0.1','附加标签更新为 proj=联合项目；proj=自研B项目；secret=一级保密；secret=二级保密；proj=自研A项目，已重新生成用户SK'),(25,1,'admin','ADMIN_REVOKE_ATTR',2,'2026-11-24 14:51:45','172.18.0.5','撤销属性：proj=自研B项目'),(26,1,'admin','KEY_GENERATE',2,'2026-11-24 14:51:56','172.18.0.5','CP-ABE私钥签发'),(27,1,'admin','ADMIN_EDIT_ATTR',2,'2026-11-24 14:51:56','172.18.0.5','部门：信息中心；职级：总监'),(28,1,'admin','ADMIN_RESTORE_ATTR',2,'2026-11-24 14:51:56','172.18.0.5','分配附加属性时恢复：proj=自研B项目'),(29,1,'admin','ADMIN_EDIT_EXTRA_ATTR',2,'2026-11-24 14:51:56','172.18.0.5','附加标签更新为 proj=联合项目；proj=自研A项目；secret=一级保密；secret=二级保密；proj=自研B项目，已重新生成用户SK'),(30,1,'admin','ADMIN_REVOKE_ATTR',2,'2026-11-24 14:55:13','127.0.0.1','撤销属性：proj=自研A项目'),(31,1,'admin','ADMIN_RESTORE_ATTR',2,'2026-11-24 14:55:13','127.0.0.1','恢复属性：proj=自研A项目'),(32,1,'admin','ADMIN_REVOKE_ATTR',2,'2026-11-24 14:56:47','172.18.0.5','撤销属性：proj=自研B项目'),(33,1,'admin','KEY_GENERATE',2,'2026-11-24 14:56:55','172.18.0.5','CP-ABE私钥签发'),(34,1,'admin','ADMIN_EDIT_ATTR',2,'2026-11-24 14:56:55','172.18.0.5','部门：信息中心；职级：总监'),(35,1,'admin','ADMIN_RESTORE_ATTR',2,'2026-11-24 14:56:55','172.18.0.5','分配附加属性时恢复：proj=自研B项目'),(36,1,'admin','ADMIN_EDIT_EXTRA_ATTR',2,'2026-11-24 14:56:55','172.18.0.5','附加标签更新为 proj=联合项目；proj=自研A项目；secret=一级保密；secret=二级保密；proj=自研B项目，已重新生成用户SK'),(37,1,'admin','ADMIN_REVOKE_ATTR',2,'2026-11-24 14:57:18','172.18.0.5','撤销属性：proj=自研B项目'),(38,1,'admin','KEY_GENERATE',2,'2026-11-24 14:57:32','172.18.0.5','CP-ABE私钥签发'),(39,1,'admin','ADMIN_EDIT_ATTR',2,'2026-11-24 14:57:32','172.18.0.5','部门：信息中心；职级：总监'),(40,1,'admin','ADMIN_RESTORE_ATTR',2,'2026-11-24 14:57:32','172.18.0.5','分配附加属性时恢复：proj=自研B项目'),(41,1,'admin','ADMIN_EDIT_EXTRA_ATTR',2,'2026-11-24 14:57:32','172.18.0.5','附加标签更新为 proj=联合项目；proj=自研A项目；secret=一级保密；secret=二级保密；proj=自研B项目，已重新生成用户SK'),(42,1,'admin','ADMIN_REVOKE_ATTR',2,'2026-11-24 15:03:06','127.0.0.1','撤销属性：proj=自研A项目'),(43,1,'admin','KEY_GENERATE',2,'2026-11-24 15:03:06','127.0.0.1','CP-ABE私钥签发'),(44,1,'admin','ADMIN_EDIT_ATTR',2,'2026-11-24 15:03:06','127.0.0.1','部门：信息中心；职级：总监'),(45,1,'admin','ADMIN_RESTORE_ATTR',2,'2026-11-24 15:03:06','127.0.0.1','重新分配附加属性并移除撤销记录：proj=自研A项目'),(46,1,'admin','ADMIN_EDIT_EXTRA_ATTR',2,'2026-11-24 15:03:06','127.0.0.1','附加标签更新为 proj=联合项目；proj=自研B项目；secret=一级保密；secret=二级保密；proj=自研A项目，已重新生成用户SK'),(47,1,'admin','ADMIN_REVOKE_ATTR',2,'2026-11-24 15:03:06','127.0.0.1','撤销属性：proj=自研A项目'),(48,1,'admin','ADMIN_RESTORE_ATTR',2,'2026-11-24 15:03:06','127.0.0.1','恢复属性并删除撤销记录：proj=自研A项目'),(49,1,'admin','ADMIN_REVOKE_ATTR',2,'2026-11-24 15:04:40','172.18.0.5','撤销属性：proj=自研B项目'),(50,1,'admin','ADMIN_RESTORE_ATTR',2,'2026-11-24 15:04:45','172.18.0.5','恢复属性并删除撤销记录：proj=自研B项目'),(51,1,'admin','ADMIN_REVOKE_ATTR',2,'2026-11-24 15:07:52','127.0.0.1','撤销属性：proj=自研A项目'),(52,1,'admin','KEY_GENERATE',2,'2026-11-24 15:07:52','127.0.0.1','CP-ABE私钥签发'),(53,1,'admin','ADMIN_EDIT_ATTR',2,'2026-11-24 15:07:52','127.0.0.1','部门：信息中心；职级：总监'),(54,1,'admin','ADMIN_RESTORE_ATTR',2,'2026-11-24 15:07:52','127.0.0.1','重新分配附加属性并移除撤销记录：proj=自研A项目'),(55,1,'admin','ADMIN_EDIT_EXTRA_ATTR',2,'2026-11-24 15:07:52','127.0.0.1','附加标签更新为 proj=联合项目；proj=自研B项目；secret=一级保密；secret=二级保密；proj=自研A项目，已重新生成用户SK'),(56,1,'admin','ADMIN_REVOKE_ATTR',2,'2026-11-24 15:09:14','172.18.0.5','撤销属性：proj=自研A项目'),(57,1,'admin','KEY_GENERATE',2,'2026-11-24 15:09:28','172.18.0.5','CP-ABE私钥签发'),(58,1,'admin','ADMIN_EDIT_ATTR',2,'2026-11-24 15:09:28','172.18.0.5','部门：信息中心；职级：总监'),(59,1,'admin','ADMIN_RESTORE_ATTR',2,'2026-11-24 15:09:28','172.18.0.5','重新分配附加属性并移除撤销记录：proj=自研A项目'),(60,1,'admin','ADMIN_EDIT_EXTRA_ATTR',2,'2026-11-24 15:09:28','172.18.0.5','附加标签更新为 proj=联合项目；proj=自研B项目；secret=一级保密；secret=二级保密；proj=自研A项目，已重新生成用户SK');
/*!40000 ALTER TABLE `operation_log` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `system_attribute`
--

DROP TABLE IF EXISTS `system_attribute`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `system_attribute` (
  `id` int NOT NULL AUTO_INCREMENT,
  `attribute_type` varchar(20) NOT NULL,
  `attribute_value` varchar(50) NOT NULL,
  `is_enabled` tinyint(1) NOT NULL DEFAULT '1',
  `create_time` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_system_attribute_type_value` (`attribute_type`,`attribute_value`),
  KEY `idx_system_attribute_type` (`attribute_type`)
) ENGINE=InnoDB AUTO_INCREMENT=47 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `system_attribute`
--

LOCK TABLES `system_attribute` WRITE;
/*!40000 ALTER TABLE `system_attribute` DISABLE KEYS */;
INSERT INTO `system_attribute` (`id`, `attribute_type`, `attribute_value`, `is_enabled`, `create_time`) VALUES (14,'role','系统管理员',1,'2026-11-24 10:50:33'),(15,'role','部门管理员',0,'2026-11-24 10:50:33'),(16,'role','普通用户',0,'2026-11-24 10:50:33'),(17,'department','研发部',1,'2026-11-24 10:50:33'),(18,'department','产品部',0,'2026-11-24 10:50:33'),(19,'department','财务部',1,'2026-11-24 10:50:33'),(20,'department','人事部',0,'2026-11-24 10:50:33'),(21,'department','市场部',1,'2026-11-24 10:50:33'),(22,'rank','员工',0,'2026-11-24 10:50:33'),(23,'rank','主管',0,'2026-11-24 10:50:33'),(24,'rank','经理',1,'2026-11-24 10:50:33'),(25,'rank','高级经理',0,'2026-11-24 10:50:33'),(26,'rank','总监',1,'2026-11-24 10:50:33'),(27,'department','运维部',1,'2026-11-24 14:35:40'),(28,'department','人力资源部',1,'2026-11-24 14:35:40'),(29,'department','信息中心',1,'2026-11-24 14:35:40'),(30,'rank','实习生',1,'2026-11-24 14:35:40'),(31,'rank','专员',1,'2026-11-24 14:35:40'),(32,'role','项目成员',1,'2026-11-24 14:35:40'),(33,'role','项目负责人',1,'2026-11-24 14:35:40'),(34,'role','审计员',1,'2026-11-24 14:35:40'),(35,'proj','自研A项目',1,'2026-11-24 14:35:40'),(36,'proj','自研B项目',1,'2026-11-24 14:35:40'),(37,'proj','联合项目',1,'2026-11-24 14:35:40'),(38,'secret','一级保密',1,'2026-11-24 14:35:40'),(39,'secret','二级保密',1,'2026-11-24 14:35:40');
/*!40000 ALTER TABLE `system_attribute` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `user`
--

DROP TABLE IF EXISTS `user`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `user` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `username` varchar(50) NOT NULL,
  `password` varchar(60) NOT NULL,
  `department` varchar(50) NOT NULL,
  `rank` varchar(50) NOT NULL,
  `role` varchar(50) NOT NULL,
  `abe_private_key` longblob COMMENT 'Charm-Crypto CP-ABE 用户私钥 sk',
  `is_enabled` tinyint(1) NOT NULL DEFAULT '1',
  `system_role` varchar(10) NOT NULL DEFAULT 'USER',
  `create_time` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `username` (`username`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `user`
--

LOCK TABLES `user` WRITE;
/*!40000 ALTER TABLE `user` DISABLE KEYS */;
INSERT INTO `user` (`id`, `username`, `password`, `department`, `rank`, `role`, `abe_private_key`, `is_enabled`, `system_role`, `create_time`) VALUES (1,'admin','$2b$12$ZpbR1ji2kBpS90RiNYw11eufB7chSjxKrFjPxK.vYOW3dbeK9YNEy','人事部','经理','系统管理员',_binary '{\"mode\":\"mock\",\"uid\":1,\"attributes\":{\"department\":\"人事部\",\"rank\":\"经理\",\"role\":\"系统管理员\",\"proj\":[\"自研A项目\"],\"secret\":[\"一级保密\"]}}',1,'ADMIN','2026-11-24 10:51:23'),(2,'myeonyeee','$2b$12$UM1sw4WifwJLxYfag5yNzO99hxhb34kGwnRzbfQpY8byuE0NOnOYm','信息中心','总监','项目成员',_binary '{\"mode\":\"mock\",\"uid\":2,\"attributes\":{\"department\":\"信息中心\",\"rank\":\"总监\",\"role\":\"项目成员\",\"proj\":[\"联合项目\",\"自研A项目\",\"自研B项目\"],\"secret\":[\"一级保密\",\"二级保密\"]}}',1,'USER','2026-11-24 14:44:03');
/*!40000 ALTER TABLE `user` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `user_ext_attr`
--

DROP TABLE IF EXISTS `user_ext_attr`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `user_ext_attr` (
  `id` int NOT NULL AUTO_INCREMENT,
  `user_id` bigint NOT NULL,
  `attr_key` varchar(20) NOT NULL,
  `attr_value` varchar(50) NOT NULL,
  `create_time` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_user_ext_attr_pair` (`user_id`,`attr_key`,`attr_value`),
  KEY `idx_user_ext_attr_user` (`user_id`),
  CONSTRAINT `user_ext_attr_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `user` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=8 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `user_ext_attr`
--

LOCK TABLES `user_ext_attr` WRITE;
/*!40000 ALTER TABLE `user_ext_attr` DISABLE KEYS */;
INSERT INTO `user_ext_attr` (`id`, `user_id`, `attr_key`, `attr_value`, `create_time`) VALUES (1,1,'proj','自研A项目','2026-11-24 14:45:32'),(2,1,'secret','一级保密','2026-11-24 14:45:32'),(3,2,'proj','自研A项目','2026-11-24 14:45:44'),(4,2,'proj','自研B项目','2026-11-24 14:45:44'),(5,2,'proj','联合项目','2026-11-24 14:45:44'),(6,2,'secret','一级保密','2026-11-24 14:45:44'),(7,2,'secret','二级保密','2026-11-24 14:45:44');
/*!40000 ALTER TABLE `user_ext_attr` ENABLE KEYS */;
UNLOCK TABLES;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-11-24 15:15:52
