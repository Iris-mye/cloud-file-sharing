# 用户模块接口说明

本阶段只包含用户注册、登录和 JWT 身份认证，不包含用户属性修改、文件或操作日志功能。

## 启动准备

```bash
cd cloud-file-sharing/backend
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
# 修改 .env 中数据库连接和至少 32 字符的 JWT_SECRET_KEY
mysql -u root -p cloud_file_sharing < sql/001_create_user.sql
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Swagger UI 地址：`http://127.0.0.1:8000/docs`

## 1. 用户注册

- 地址：`POST /api/v1/users/register`
- 鉴权：无需 Token
- Content-Type：`application/json`

```json
{
  "username": "alice",
  "password": "ExamplePass123",
  "department": "研发部",
  "rank": "工程师",
  "role": "项目成员"
}
```

成功响应，HTTP `201`：

```json
{
  "code": 0,
  "message": "注册成功",
  "data": {
    "id": 1,
    "username": "alice",
    "department": "研发部",
    "rank": "工程师",
    "role": "项目成员",
    "system_role": "USER",
    "create_time": "2026-10-30T10:00:00"
  }
}
```

用户名已存在时返回 HTTP `409`，统一响应中的 `code` 为 `40900`。

## 2. 用户登录

- 地址：`POST /api/v1/users/login`
- 鉴权：无需 Token
- Content-Type：`application/json`

```json
{
  "username": "alice",
  "password": "ExamplePass123"
}
```

成功响应，HTTP `200`：

```json
{
  "code": 0,
  "message": "登录成功",
  "data": {
    "access_token": "<JWT_TOKEN>",
    "token_type": "bearer",
    "expires_in": 3600,
    "user": {
      "id": 1,
      "username": "alice",
      "department": "研发部",
      "rank": "工程师",
      "role": "项目成员",
      "system_role": "USER",
      "create_time": "2026-10-30T10:00:00"
    }
  }
}
```

账号或密码错误时返回 HTTP `401`，统一响应中的 `code` 为 `40100`。

## 3. 获取当前用户

- 地址：`GET /api/v1/users/me`
- 鉴权：`Authorization: Bearer <JWT_TOKEN>`

成功响应，HTTP `200`：

```json
{
  "code": 0,
  "message": "操作成功",
  "data": {
    "id": 1,
    "username": "alice",
    "department": "研发部",
    "rank": "工程师",
    "role": "项目成员",
    "system_role": "USER",
    "create_time": "2026-10-30T10:00:00"
  }
}
```

Token 缺失、被篡改或已过期时返回 HTTP `401`。

## 自测

先运行不依赖数据库的密码和 JWT 单元测试：

```bash
cd cloud-file-sharing/backend
source .venv/bin/activate
python -m unittest discover -s tests -v
```

完成 MySQL 建表并启动服务后，可通过 Swagger 或以下命令测试完整流程：

```bash
curl -X POST http://127.0.0.1:8000/api/v1/users/register \
  -H 'Content-Type: application/json' \
  -d '{"username":"alice","password":"ExamplePass123","department":"研发部","rank":"工程师","role":"项目成员"}'

curl -X POST http://127.0.0.1:8000/api/v1/users/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"alice","password":"ExamplePass123"}'

curl http://127.0.0.1:8000/api/v1/users/me \
  -H 'Authorization: Bearer <JWT_TOKEN>'
```
