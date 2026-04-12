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
