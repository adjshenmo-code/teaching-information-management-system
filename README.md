# Campus Academic Management System

高校课表与学生成绩管理系统（界面品牌：**知序教务**）是一个求职作品级、前后端分离的教学管理 MVP。项目面向系统管理员、教师和学生三类用户，完整实现账号、课程、教学班、课表、成绩、教师评语、匿名教学评价、Excel 两阶段导入和审计追踪。

项目采用模块化单体架构：业务数据真实写入 PostgreSQL，权限与数据范围全部由后端校验；前端角色菜单只负责改善体验，不承担安全职责。

## 核心功能

- 系统管理员
  - 幂等初始化 `admin01`、`admin02`、`admin03` 三个受保护账号。
  - 创建教师/学生账号，启禁用普通账号，重置密码。
  - 创建课程、教学班并分配教师与学生。
  - 批量导入用户与课表，先暂存校验、再事务确认。
  - 查询全校课表、成绩、评价统计、导入错误和审计日志。
- 教师
  - 只查看本人教学班与班内学生。
  - 录入、修改、发布成绩；总评由后端按 40%/60% 计算。
  - 查看成绩版本历史，修改必须填写原因。
  - 新增和修改学生评语，评语历史不可覆盖。
  - 查看本人课程的匿名教学评价，不返回学生身份。
- 学生
  - 通过 `/student/me/*` 查询本人的课表、成绩和教师评语。
  - 只评价本人真实修读的课程。
  - 在评价开放期内修改未锁定评价。
- 安全与追溯
  - Argon2id、服务端会话、HttpOnly Cookie、双提交 CSRF。
  - 登录失败锁定、首次登录改密、密码变更后旧会话失效。
  - 角色授权、对象归属校验、403 `ACCESS_DENIED` 审计。
  - SQLAlchemy ORM/参数化查询、Pydantic 输入边界、分页上限。
  - Excel 大小/扩展名/ZIP 魔数/单工作表/公式/列/引用校验。
  - PostgreSQL 触发器保护系统账号和不可变历史表。

## 页面截图

以下截图来自本项目真实运行页面，数据均为虚构演示数据。

### 管理员教学工作台

![管理员教学工作台](screenshots/admin/dashboard.png)

### 教师成绩管理

![教师成绩管理](screenshots/teacher/grades.png)

### 学生个人课表

![学生个人课表](screenshots/student/timetable.png)

移动端课表验收图位于 [`screenshots/student/timetable-mobile.png`](screenshots/student/timetable-mobile.png)。设计概念图保存在 `screenshots/concepts/`，不会冒充真实功能截图。

## 技术栈

| 层 | 技术 |
|---|---|
| 前端 | Vue 3、TypeScript、Vite、Element Plus、Vue Router、Pinia、Axios、ECharts |
| 后端 | Python 3.11、FastAPI、SQLAlchemy 2、Alembic、Pydantic、openpyxl |
| 数据库 | PostgreSQL 16；自动化测试使用 SQLite 内存库 |
| 认证 | 数据库存储随机会话摘要、Argon2id、Cookie + CSRF |
| 部署 | Docker、Docker Compose、Nginx、PostgreSQL |
| 测试 | pytest、FastAPI TestClient、Vitest、Vue Test Utils、真实浏览器验收 |

## 架构

```mermaid
flowchart LR
    B["浏览器\n管理员 / 教师 / 学生"] --> N["Nginx\nTLS / CSP / 反向代理"]
    N --> V["Vue 3 SPA"]
    N --> F["FastAPI 模块化单体"]
    F --> A["认证与授权"]
    F --> D["课程 / 教学班 / 课表"]
    F --> G["成绩 / 评语 / 教学评价"]
    F --> I["Excel 暂存与确认"]
    F --> L["统一审计"]
    A --> P[("PostgreSQL")]
    D --> P
    G --> P
    I --> P
    L --> P
```

详细设计：

- [系统架构](docs/ARCHITECTURE.md)
- [数据库设计](docs/DATABASE.md)
- [API 清单](docs/API.md)
- [权限矩阵](docs/PERMISSION_MATRIX.md)
- [安全设计](docs/SECURITY.md)
- [测试策略](docs/TESTING.md)

## Docker 快速启动

前置条件：Docker Engine / Docker Desktop 与 Docker Compose。

```powershell
Copy-Item .env.example .env
```

先修改 `.env` 中的 `APP_SECRET_KEY`、`POSTGRES_PASSWORD`、`SYSTEM_ADMIN_INITIAL_PASSWORD` 和 `DEMO_PASSWORD`。然后运行：

```powershell
docker compose up -d --build
docker compose ps
```

访问：

- 系统入口：<http://localhost:8080>
- 后端就绪检查：<http://localhost:8080/api/v1/health/ready>
- 开发环境 API 文档：<http://localhost:8080/api/docs>

停止服务：

```powershell
docker compose down
```

数据库使用命名卷 `campus_postgres_data` 持久化；普通 `down` 不会删除数据。只有明确执行 `docker compose down -v` 才会删除演示数据库。

## 本地开发

### 1. 后端

在项目根目录准备 `.env` 后：

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".\backend[dev]"
Set-Location backend
..\.venv\Scripts\alembic.exe upgrade head
..\.venv\Scripts\python.exe -m scripts.init_system
..\.venv\Scripts\python.exe -m scripts.seed_demo
..\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

默认配置使用 PostgreSQL。若只做轻量本地调试，可临时将 `DATABASE_URL` 设置为 `sqlite:///./campus-dev.db`；生产部署必须使用 PostgreSQL。

### 2. 前端

另开终端：

```powershell
Set-Location frontend
npm ci
npm run dev
```

访问 <http://localhost:5173>。Vite 会将 `/api` 代理到 `http://127.0.0.1:8000`。

## 演示账号

仅当 `APP_ENV=development` 且 `SEED_DEMO=true` 时生成以下虚构数据：

| 角色 | 用户名 | 本地示例密码 |
|---|---|---|
| 管理员 | `admin01` | `.env` 中的 `SYSTEM_ADMIN_INITIAL_PASSWORD` |
| 教师 | `teacher01` | `.env` 中的 `DEMO_PASSWORD` |
| 学生 | `student001` | `.env` 中的 `DEMO_PASSWORD` |

`.env.example` 中的已知密码只用于本地作品展示，绝不能用于公网或生产环境。前端构建产物不包含演示密码。生产环境不运行演示数据脚本，三个系统管理员首次登录必须修改初始化密码。

## Excel 导入

模板：

- [`templates/users-import-template.xlsx`](templates/users-import-template.xlsx)
- [`templates/timetable-import-template.xlsx`](templates/timetable-import-template.xlsx)

重新生成模板：

```powershell
.\.venv\Scripts\python.exe scripts\create_import_templates.py
```

导入采用“上传 → 暂存 → 校验 → 错误报告 → 管理员确认 → 单事务写入”流程。含公式、错误引用、异常星期/节次或格式不正确的工作簿会被拒绝，不会产生部分正式数据。

## 环境变量

| 变量 | 作用 |
|---|---|
| `APP_ENV` | `development`、`test` 或 `production` |
| `APP_SECRET_KEY` | 应用密钥；生产环境必须使用高强度随机值 |
| `DATABASE_URL` | SQLAlchemy 数据库连接串 |
| `POSTGRES_DB` / `POSTGRES_USER` / `POSTGRES_PASSWORD` | Compose PostgreSQL 配置 |
| `SESSION_COOKIE_SECURE` | 生产环境必须为 `true` |
| `SESSION_TTL_MINUTES` | 会话有效期 |
| `CORS_ORIGINS` | 逗号分隔的明确来源白名单；拒绝 `*` |
| `MAX_UPLOAD_BYTES` | Excel 上传上限，默认 5 MiB |
| `LOGIN_MAX_FAILURES` | 账号临时锁定前允许的连续失败次数 |
| `LOGIN_LOCK_MINUTES` | 登录锁定时长 |
| `SEED_DEMO` | 是否生成本地虚构演示数据 |
| `SYSTEM_ADMIN_INITIAL_PASSWORD` | 三个系统管理员初始化密码 |
| `DEMO_PASSWORD` | 教师/学生演示账号密码 |

## 测试与质量检查

后端：

```powershell
Set-Location backend
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
..\.venv\Scripts\ruff.exe check --no-cache app scripts tests
..\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -q
```

前端：

```powershell
Set-Location frontend
npm run typecheck
npm test
npm run build
```

当前自动化回归覆盖未登录访问、垂直/水平越权、系统账号保护、CSRF、SQL 注入输入、成绩范围与后端计算、修改历史、锁定成绩、匿名评价、重复评价、XSS 文本、Excel 格式与公式拒绝等高风险路径。CI 配置位于 [`.github/workflows/ci.yml`](.github/workflows/ci.yml)。

## 生产部署

1. 设置 `APP_ENV=production`、`SESSION_COOKIE_SECURE=true`、`SEED_DEMO=false`。
2. 使用密码管理系统生成所有 Secret，不提交 `.env`。
3. 复制并修改 `deploy/nginx/nginx.production.conf.example` 中的域名。
4. 将证书以私密方式挂载为 `deploy/tls/fullchain.pem` 和 `deploy/tls/privkey.pem`，不要提交私钥。
5. 使用生产覆盖配置：

```powershell
docker compose -f compose.yaml -f deploy/docker-compose.production.yml up -d --build
```

生产配置启用 HTTPS、HSTS、安全响应头、Secure Cookie，并关闭 Swagger/OpenAPI 与演示数据。

## 安全设计摘要

- 会话令牌只以 SHA-256 摘要保存在数据库，原始令牌只进入 HttpOnly Cookie。
- CSRF Cookie 可读但会话 Cookie不可读，改变状态的请求必须匹配 `X-CSRF-Token`。
- 每个业务接口执行认证、账号状态、角色、对象范围与业务状态检查。
- 教师对象查询强制匹配 `teaching_class.teacher_id == current_teacher.id`。
- 学生查询从当前会话解析学生身份，不接收可篡改的学生 ID。
- 成绩总评、版本和历史由同一后端事务维护。
- 匿名评价接口使用明确字段投影，不返回学生 ID、姓名或学号。
- 审计脱敏器拒绝密码、哈希、Cookie、令牌和 Secret 字段。
- PostgreSQL 触发器拒绝修改/删除审计日志、成绩历史、评语历史和受保护系统账号字段。

## 项目局限

- 这是教学管理 MVP，不包含选课、自动排课、缴费、宿舍、招生或学籍异动。
- 一个教学班当前只支持一名主讲教师。
- Excel 导入在请求内完成，超大规模场景应改为隔离的异步任务队列与对象存储。
- 评价期由初始化数据创建，尚未提供管理员可视化配置页面。
- Element Plus 使用完整样式包，首屏 vendor 体积仍有进一步按需拆分空间。
- 当前不提供邮件、短信、统一身份认证或第三方消息集成。

## 后续规划

- 增加管理员评价期配置与成绩批量发布页面。
- 使用后台任务处理大型导入并提供进度推送。
- 接入学校 SSO/OIDC、细化院系管理员数据范围。
- 增加 PostgreSQL 专用集成测试、覆盖率门禁和依赖漏洞扫描。
- 增加无障碍审计、视觉回归和多浏览器 E2E。

## License

[MIT](LICENSE)
