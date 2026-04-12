# AI Girlfriend Server

## 本地启动

### 1. 启动基础设施

```bash
cd dockers/local_development
docker compose up -d
```

MinIO 的 `minio-init` 容器会自动创建 bucket，等待约 15 秒。

MinIO 控制台：http://localhost:9001（账号 `aigf_minio` / `aigf_minio_password`）

### 2. 安装依赖

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. 配置环境变量

```bash
cp .env.example .env
# 本地开发默认值已可用，无需修改
```

### 4. 执行数据库迁移

```bash
alembic revision --autogenerate -m "init"
alembic upgrade head
```

### 5. 写入种子数据（可选）

```bash
python -m seeds.dev
```

创建两个测试用户和一个 NPC（Madalyn）：
- `test@example.com` / `password123`
- `test2@example.com` / `password123`

### 6. 启动服务

```bash
uvicorn app.main:app --reload
```

API 文档：http://localhost:8000/docs

---

## 模型路由服务（可选）

项目内置了一个轻量的 OpenAI 兼容代理，支持将不同模型请求路由到不同后端地址（适用于自部署多模型场景）。

### 配置路由表

```bash
cp model_router/routes.yaml.example model_router/routes.yaml
# 编辑 routes.yaml，填写实际后端地址
```

```yaml
# model_router/routes.yaml
llm: http://192.168.1.10:8080/v1
embedding: http://192.168.1.11:8080/v1
```

### 启动路由服务

```bash
# 依赖已含在主项目 requirements.txt 中（需额外装 pyyaml）
pip install pyyaml
uvicorn model_router.main:app --host 0.0.0.0 --port 9090
```

### 接入主项目

修改 `.env`，将 `LLM_BASE_URL` 指向路由服务：

```env
LLM_BASE_URL=http://localhost:9090/v1
```

其他配置（`LLM_MODEL`、`LLM_EMBEDDING_MODEL` 等）保持不变，路由服务按 model 名称转发。

管理接口：`GET /health` 查看当前路由表，`POST /admin/reload` 热重载配置。

---

## 新增迁移

修改 model 后执行：

```bash
alembic revision --autogenerate -m "描述"
alembic upgrade head
```

回滚一步：

```bash
alembic downgrade -1
```

---

## 切换到生产数据库 / S3

只需修改 `.env`：

```env
DATABASE_URL=postgresql+asyncpg://user:pass@prod-host:5432/dbname
REDIS_URL=redis://prod-host:6379/0
AWS_ACCESS_KEY_ID=your-key
AWS_SECRET_ACCESS_KEY=your-secret
AWS_S3_BUCKET=your-bucket
AWS_S3_ENDPOINT_URL=        # 留空走真实 AWS S3
AWS_S3_REGION=ap-southeast-1
```
