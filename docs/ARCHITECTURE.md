# 系统架构设计

## 1. 架构目标

系统采用前后端分离的模块化单体架构。它保留单体应用易于部署、事务一致性强的特点，同时以清晰的业务模块边界避免所有逻辑堆积在少数文件中。

核心质量目标：

1. 三类角色只能访问其被授权的功能和数据范围。
2. 成绩、教师评语、审计日志和导入过程可追溯。
3. Excel 导入先校验后确认，正式写入全部成功或全部回滚。
4. 会话可即时吊销，密码修改后旧会话失效。
5. 关键不变量同时由应用层和数据库层保护。
6. 本地开发、自动化测试和 Docker 部署使用同一套配置模型。

## 2. 总体架构

```mermaid
flowchart LR
    B["浏览器<br/>Vue 3 SPA"] -->|HTTPS| N["Nginx<br/>静态资源 / 安全响应头 / 反向代理"]
    N -->|/api/v1| A["FastAPI 模块化单体"]
    A --> AU["认证与授权"]
    A --> BM["业务模块"]
    A --> IM["导入与审计"]
    AU --> P[("PostgreSQL")]
    BM --> P
    IM --> P
    A -->|结构化日志| L["容器标准输出"]
```

生产流量只暴露 Nginx。PostgreSQL 与后端不直接暴露到公网。前端请求统一访问相对路径 `/api/v1`，避免在构建产物中写死后端地址。

## 3. 后端分层

每个业务模块原则上包含：

```text
router.py       HTTP 路由、依赖注入、状态码
schemas.py      Pydantic 输入输出模型
service.py      业务规则、权限数据范围、事务边界
repository.py   SQLAlchemy 查询和持久化
models.py       SQLAlchemy 数据模型
permissions.py  仅在模块需要额外对象级授权时存在
```

调用方向固定为：

```text
router -> service -> repository -> database
                 \-> audit service
```

约束：

- Router 不直接操作数据库。
- Repository 不处理 HTTP 状态码或角色判断。
- Service 是事务、业务规则和对象级授权的主要边界。
- Core 提供跨模块基础能力，不反向依赖业务模块。
- 模块之间优先通过 Service 协作，禁止直接修改其他模块的数据表。

## 4. 后端模块职责

| 模块 | 职责 |
|---|---|
| `core` | 配置、错误响应、请求 ID、中间件、安全响应头、限流抽象 |
| `auth` | 登录、登出、会话、CSRF、密码修改、登录锁定 |
| `users` | 用户、角色、账号状态、系统账号保护、密码重置 |
| `students` | 学生档案与“当前学生”数据范围 |
| `teachers` | 教师档案与“当前教师”数据范围 |
| `courses` | 课程主数据 |
| `teaching_classes` | 教学班、任课教师、学年学期 |
| `enrollments` | 教学班学生关系 |
| `timetables` | 课表条目和课表查询 |
| `grades` | 成绩、计算、状态、版本控制、修改历史 |
| `student_comments` | 教师对学生的评语及修改历史 |
| `teaching_evaluations` | 学生匿名教学评价、评价周期、统计 |
| `imports` | 用户/课表 Excel 上传、暂存、校验、确认 |
| `audit` | 审计事件、登录日志、字段脱敏、拒绝访问记录 |
| `database` | Engine、Session、Base、事务辅助 |
| `tests` | 单元、集成、安全和导入回滚测试 |

## 5. 前端架构

```mermaid
flowchart TD
    R["Vue Router"] --> G["登录与角色路由守卫"]
    G --> L["统一布局"]
    L --> P["Admin / Teacher / Student 页面"]
    P --> S["Pinia Stores"]
    P --> Q["API Services"]
    S --> Q
    Q --> X["Axios 实例<br/>CSRF / 401 / 错误规范化"]
    X --> API["/api/v1"]
```

前端的角色菜单和路由守卫只用于改善体验。真正的权限判断全部在后端完成。前端不持有明文会话令牌，不允许通过路由参数指定当前学生身份。

前端按领域拆分页面和 API 服务，复用以下通用组件：

- 页面标题、筛选栏、分页表格。
- 加载骨架、空状态、错误状态。
- 风险操作确认框。
- Excel 上传与校验报告。
- 课表网格、成绩状态标签、审计详情抽屉。

## 6. 认证与会话

采用服务端会话而不是浏览器可读 JWT：

1. 登录成功后生成至少 256 bit 的随机令牌。
2. 数据库只保存令牌的 SHA-256 哈希，不保存令牌原文。
3. 原始令牌仅写入 `HttpOnly + Secure + SameSite=Lax` Cookie。
4. 每次请求根据令牌哈希查询未吊销、未过期会话。
5. 登出、密码修改、管理员重置密码、账号禁用时吊销相关会话。
6. 用户的 `session_version` 变化时，旧版本会话统一失效。
7. 所有改变状态的接口还需校验 CSRF 双提交令牌。

该设计满足即时登出和密码修改后旧会话失效，不需要引入 Redis 或额外容器。

## 7. 授权检查流程

```mermaid
flowchart TD
    A["收到受保护请求"] --> B{"有效会话？"}
    B -- 否 --> U["401 UNAUTHENTICATED"]
    B -- 是 --> C{"账号 ACTIVE 且未锁定？"}
    C -- 否 --> U
    C -- 是 --> D{"角色允许该操作？"}
    D -- 否 --> F["403 FORBIDDEN<br/>写 ACCESS_DENIED"]
    D -- 是 --> E{"目标属于当前数据范围？"}
    E -- 否或不存在 --> F
    E -- 是 --> S{"业务状态允许？"}
    S -- 否 --> K["409 BUSINESS_STATE_CONFLICT"]
    S -- 是 --> X["执行事务并写审计"]
```

数据范围规则：

- 管理员：可访问全校业务数据，但不能绕过系统账号保护或修改不可变历史。
- 教师：查询教学班时必须把 `teacher_id == current_teacher.id` 放入数据库查询条件，不能先按 ID 查询再在内存判断。
- 学生：使用 `/student/me/...` 接口，从会话映射学生身份，不接收用于决定范围的 `student_id`。
- 教师访问越权教学班与访问不存在教学班返回相同的 403 错误结构，避免泄露目标是否存在。

## 8. 数据流

### 8.1 成绩修改

```mermaid
sequenceDiagram
    participant T as 教师浏览器
    participant A as Grades API
    participant D as PostgreSQL
    participant L as Audit Service
    T->>A: PATCH 成绩 + reason + version + CSRF
    A->>A: 会话/角色/任课范围/状态校验
    A->>D: BEGIN
    A->>D: SELECT ... FOR UPDATE
    A->>A: 计算 final_score = 40% + 60%
    A->>D: INSERT grade_histories
    A->>D: UPDATE grades WHERE version = expected
    A->>L: INSERT UPDATE_GRADE 审计
    A->>D: COMMIT
    A-->>T: 最新成绩与新 version
```

使用乐观版本号防止并发覆盖；修改过程中再加行锁保证历史和当前值在同一事务中一致。已锁定成绩不允许通过普通接口修改。

### 8.2 Excel 导入

```mermaid
flowchart LR
    U["上传 .xlsx"] --> V["文件头/大小/ZIP 魔数校验"]
    V --> P["只读解析<br/>禁用公式求值"]
    P --> T["写 import_staging_rows"]
    T --> C["整批业务校验"]
    C -->|有错误| E["展示行号/字段/原因"]
    C -->|全部通过| W["等待管理员确认"]
    W --> TX["单一数据库事务写正式表"]
    TX -->|失败| RB["全部回滚"]
    TX -->|成功| OK["记录完成状态与审计"]
```

上传阶段不直接修改正式表。确认时重新校验暂存数据和目标版本，避免“预览后数据已变化”的竞态。

### 8.3 匿名教学评价

数据库保留 `student_id` 用于唯一约束和资格校验；教师查询使用专用投影，SQL 查询结果不选择姓名、学号或 `student_id`。管理员默认仅查看聚合统计和脱敏内容，审计授权后才能执行受控调查流程（MVP 不提供身份解匿名接口）。

## 9. 审计架构

审计分为两类：

- `audit_logs`：业务操作、敏感查询、拒绝访问。
- `login_logs`：登录成功/失败、失败原因类别和来源信息。

统一审计服务接收结构化事件。写入前执行字段白名单和递归脱敏，禁止记录密码、密码哈希、Cookie、会话令牌、Authorization、数据库连接串或完整环境变量。

对于成功的写操作，业务修改和审计事件放在同一数据库事务中。对于验证失败或事务回滚事件，使用独立短事务记录失败审计，且不得包含尚未提交的敏感业务数据。

`audit_logs`、`grade_histories` 和 `student_comment_histories` 由数据库触发器拒绝 UPDATE/DELETE；应用数据库角色仅拥有所需的 INSERT/SELECT 权限。

## 10. 错误与响应规范

成功列表：

```json
{
  "data": [],
  "meta": {
    "page": 1,
    "page_size": 20,
    "total": 0
  },
  "request_id": "uuid"
}
```

失败：

```json
{
  "error": {
    "code": "FORBIDDEN",
    "message": "无权执行此操作",
    "details": []
  },
  "request_id": "uuid"
}
```

约定：

- 400：请求语义或文件格式错误。
- 401：未登录、会话过期或账号不再有效。
- 403：角色或对象数据范围不允许。
- 404：调用者有权知道但资源确实不存在。
- 409：版本冲突、已锁定、重复记录或当前状态不允许。
- 422：Pydantic 字段校验失败。
- 429：登录或敏感接口触发限流。
- 500：统一通用提示，不返回堆栈。

## 11. 配置与环境

配置全部来自环境变量并由 Pydantic Settings 启动时校验。分为 development、test、production 三种环境。生产环境：

- 强制 HTTPS 和 Secure Cookie。
- 禁用 Debug。
- OpenAPI 文档默认关闭，可显式配置受限开启。
- CORS 只允许明确列出的 Origin。
- 拒绝默认或弱数据库密码、默认管理员初始密码。

## 12. 部署拓扑

Docker Compose 服务：

| 服务 | 作用 | 外部暴露 |
|---|---|---|
| `nginx` | TLS 终止、静态资源、反向代理、安全头 | 80/443 |
| `frontend` | 构建 Vue 静态文件的多阶段镜像 | 不直接暴露 |
| `backend` | FastAPI + Uvicorn/Gunicorn | 仅内部网络 |
| `postgres` | PostgreSQL + 持久卷 | 仅内部网络 |

后端启动顺序：等待数据库健康检查 → 执行 Alembic 升级 → 可选执行幂等种子脚本 → 启动应用。迁移和应用启动应通过明确的 entrypoint 顺序执行，不能依赖固定 sleep。

## 13. 明确不在 MVP 内的范围

- 选课业务和自动排课算法。
- 缴费、宿舍、招生、学籍异动。
- 多校区租户隔离。
- 学生评价身份解匿名工作流。
- 消息队列、微服务、Redis 分布式会话。
- 完整教务审批流和电子签章。

