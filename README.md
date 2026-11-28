# 苇鹤迁护·夜航接力岗撤班校核

基础设施 / 数据库 · 事务隔离级别与写偏差复现 · 小型纯后端服务

苇鹤迁护站的十一人候鸟夜航观测组轮班维护红外接力点。班长从电子表格点验在岗人手，两个调度员可能同时批准不同岗位撤班，每份批单看似合规却会把同一接力点留空，事后也缺少可复演的事务证据。服务接收接力点在岗表与两份同步撤班申请，对照两种事务隔离级别，将缺岗和重新审批结果交给总调度员。

## 模块

1. 接力点班表
2. 同步撤班申请
3. 隔离级别校核
4. 总调度审批交接

## 核心机制

两条 PostgreSQL 会话先分别读取同一接力点的在岗人数，再依次尝试更新不同岗位。同一输入分别在 REPEATABLE READ 和 SERIALIZABLE 下运行。记录真实 SQLSTATE，出现 40001 就在新事务重新读取班表并检查人数底线。

仅复演同一接力点的两份申请，使用每次运行独立的短生命周期实验表。实验表在正常结束和异常返回时清理。

## 启动

```bash
cp .env.example .env
docker compose up --build -d --wait
docker compose exec -T backend python -m scripts.seed_demo
```

API 网关 `http://127.0.0.1:18475`。直接后端端口为 `19475`，数据库端口为 `17975`。
查看 `/health`、`/api/profile` 和 `/openapi.json`。各端口默认仅监听本地回环地址。

| 服务 | 职责 |
|---|---|
| gateway | NGINX API 反向代理 |
| backend | Python 3.11、FastAPI、Pydantic、SQLAlchemy |
| worker | SQL 持久队列、业务执行和运行证据 |
| db | PostgreSQL 16 / 输入、任务、证据和审计 |
| redis | Worker 心跳与依赖健康 |

## 演示权限

三个账户共用本地演示密码 `Xuzhe-lab-2026`。关闭 `SEED_DEMO` 后启动时跳过演示种子。
如需接入其他客户端，使用实际配置覆盖示例签名密钥及数据库口令。

| 账户 | 能力 |
|---|---|
| `viewer@demo.local` | 读取输入、任务和下载已完成证据 |
| `operator@demo.local` | 读取并提交输入和执行任务 |
| `admin@demo.local` | 以上权限及读取审计记录 |

## 业务交班剧本

1. 访问 `http://127.0.0.1:18475/health`，确认数据库与 worker 就绪。
2. POST `/api/auth/login` 取得操作员 JWT。随后的鉴权请求使用 `Authorization: Bearer <access_token>`。
3. GET `/api/batches` 获取交班样本 ID，再 GET `/api/batches/{id}` 读取输入和校验和。
4. POST `/api/batches` 保存这次交班快照，请求示例如下。
5. POST `/api/runs` 携带 `{"input_id":"<新批次 ID>"}` 创建后台执行。
6. GET `/api/runs/{id}` 直到状态为 `succeeded`，检查证据。
7. GET `/api/runs/{id}/export` 下载 JSON。管理员可以从 `/api/audit` 查到创建、排队和完成记录。

```json
{
  "label": "交班验证",
  "data": {
    "relay": "WH-芦洲东台",
    "minimum_observers": 1,
    "roster": [
      {
        "post": "东岸望台",
        "observer": "方群"
      },
      {
        "post": "潮沟转接",
        "observer": "陈箐"
      },
      {
        "post": "堤口备用",
        "observer": "陶松",
        "active": false
      }
    ],
    "withdrawal_posts": [
      "东岸望台",
      "潮沟转接"
    ]
  }
}
```

## 目录与配置

- `backend/src/domain/` 包含业务规格、输入、样本和机制实现。
- `backend/src/routes/`、`services/`、`repositories/` 对应接口、执行和存取。
- `backend/src/models.py` 定义用户、批次、任务、运行证据与审计表。
- `backend/src/constants.py` 和 OpenAPI 定义角色与运行状态。任务状态依次为 queued、running、succeeded 或 failed。
- `.env.example` 包含回环端口、数据库驱动、Redis 地址、JWT 与 seed 配置。
- 开发时可以用 `docker compose up -d --build backend worker` 单独迭代 Python 服务。BI 或其他下游可读取导出的 JSON。
- 停止并清除本次演示数据使用 `docker compose down -v --remove-orphans`。

## 许可证

本批项目使用 MIT License，见 LICENSE。
