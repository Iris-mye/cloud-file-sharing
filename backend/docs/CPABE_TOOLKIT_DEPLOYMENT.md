# Bethencourt CP-ABE Toolkit 部署说明

项目不在 Python 虚拟环境中安装 `cpabe` 包。CP-ABE 使用原版
Bethencourt toolkit 的 C 语言命令行程序，FastAPI 通过 `subprocess` 调用：

- `cpabe-setup`
- `cpabe-keygen`
- `cpabe-enc`
- `cpabe-dec`

## Linux 编译依赖

以下示例适用于 Debian/Ubuntu 构建环境：

```bash
apt-get update
apt-get install -y build-essential flex bison libgmp-dev libssl-dev wget
```

还需要从可信镜像获取并编译以下源码：

1. PBC 密码学配对库。
2. libbswabe。
3. Bethencourt CP-ABE toolkit。

源码目录中通常执行：

```bash
./configure --prefix=/usr/local
make
make install
ldconfig
```

PBC、libbswabe 和 cpabe toolkit 的安装顺序不能颠倒。应优先使用项目组保存的固定版本源码归档，避免构建时依赖来源不明的在线文件。

## 安装验证

```bash
command -v cpabe-setup
command -v cpabe-keygen
command -v cpabe-enc
command -v cpabe-dec
ldconfig -p | grep -E 'libpbc|libbswabe'
```

四个命令都必须有可执行权限。若安装在非默认目录，需要在 `.env` 中配置完整路径。

## 项目配置

```dotenv
CPABE_SETUP_BINARY=/usr/local/bin/cpabe-setup
CPABE_KEYGEN_BINARY=/usr/local/bin/cpabe-keygen
CPABE_ENCRYPT_BINARY=/usr/local/bin/cpabe-enc
CPABE_DECRYPT_BINARY=/usr/local/bin/cpabe-dec
CPABE_COMMAND_TIMEOUT_SECONDS=30
```

程序禁止通过 shell 拼接策略字符串；策略作为独立命令参数传递。所有命令返回码都会检查，标准错误不会写入业务日志。

## 异常映射

| 场景 | HTTP 状态 | 业务码 |
|---|---:|---:|
| cpabe 程序不存在或无执行权限 | 503 | 50301 |
| cpabe-enc 策略语法错误 | 422 | 42201 |
| cpabe-dec 解密失败或属性不满足 | 403 | 40300 |
| cpabe 命令其他失败 | 502 | 50201 |
| cpabe 命令执行超时 | 504 | 50401 |

应用层仍须在调用 `cpabe-dec` 前检查当前用户属性是否满足文件策略。应用层属性撤销通过修改用户属性生效，不修改已经生成的 CP-ABE 密文和底层密钥。

## 容器部署注意事项

后续 Dockerfile 必须在镜像内编译并安装 PBC、libbswabe 和 cpabe toolkit。不能只在宿主机安装后假设容器内可见这些二进制和动态库。
