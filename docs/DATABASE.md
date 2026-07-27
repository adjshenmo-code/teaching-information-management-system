# 数据库设计

## 1. 设计原则

- PostgreSQL 是唯一正式数据源，不使用内存数组模拟业务数据。
- 主键统一使用 UUID；面向用户的学号、工号、课程号和班级号另设唯一业务键。
- 时间统一以 `TIMESTAMPTZ` 存储，API 输出 ISO 8601，界面按用户时区显示。
- 成绩使用 `NUMERIC(5,2)`，禁止二进制浮点。
- 所有外键显式定义删除策略，历史数据默认 `RESTRICT`。
- 业务写入由 Service 管理事务；Repository 不自行提交。
- 系统账号和不可变历史由应用校验与数据库触发器双重保护。
- JSONB 只用于审计快照和导入暂存，不替代结构化业务字段。

## 2. ER 关系

```mermaid
erDiagram
    USERS ||--o{ USER_ROLES : has
    ROLES ||--o{ USER_ROLES : grants
    USERS ||--o{ AUTH_SESSIONS : owns
    USERS ||--o{ LOGIN_LOGS : attempts
    USERS ||--o| STUDENTS : profile
    USERS ||--o| TEACHERS : profile
    COURSES ||--o{ TEACHING_CLASSES : offers
    TEACHERS ||--o{ TEACHING_CLASSES : teaches
    TEACHING_CLASSES ||--o{ ENROLLMENTS : contains
    STUDENTS ||--o{ ENROLLMENTS : joins
    TEACHING_CLASSES ||--o{ TIMETABLE_ENTRIES : schedules
    STUDENTS ||--o{ GRADES : receives
    TEACHING_CLASSES ||--o{ GRADES : grades
    GRADES ||--o{ GRADE_HISTORIES : changes
    STUDENTS ||--o{ STUDENT_COMMENTS : receives
    TEACHING_CLASSES ||--o{ STUDENT_COMMENTS : contextualizes
    STUDENT_COMMENTS ||--o{ STUDENT_COMMENT_HISTORIES : changes
    EVALUATION_PERIODS ||--o{ TEACHING_EVALUATIONS : controls
    STUDENTS ||--o{ TEACHING_EVALUATIONS : submits
    TEACHING_CLASSES ||--o{ TEACHING_EVALUATIONS : evaluates
    IMPORT_JOBS ||--o{ IMPORT_STAGING_ROWS : stages
    IMPORT_JOBS ||--o{ IMPORT_ERRORS : reports
    USERS ||--o{ AUDIT_LOGS : acts
```

## 3. 枚举与状态

优先使用带数据库 `CHECK` 的短字符串而非 PostgreSQL 原生 ENUM，便于 Alembic 演进：

| 名称 | 可选值 |
|---|---|
| 用户状态 | `ACTIVE`, `DISABLED` |
| 角色代码 | `SYSTEM_ADMIN`, `TEACHER`, `STUDENT` |
| 学期 | `SPRING`, `SUMMER`, `AUTUMN`, `WINTER` |
| 选课状态 | `ACTIVE`, `DROPPED` |
| 成绩状态 | `DRAFT`, `PUBLISHED`, `LOCKED` |
| 评价状态 | `DRAFT`, `SUBMITTED`, `LOCKED` |
| 评价周期状态 | `SCHEDULED`, `OPEN`, `CLOSED` |
| 导入类型 | `TEACHERS`, `STUDENTS`, `TIMETABLE` |
| 导入状态 | `UPLOADED`, `VALIDATING`, `INVALID`, `READY`, `COMMITTING`, `COMPLETED`, `FAILED`, `CANCELLED` |
| 审计结果 | `SUCCESS`, `FAILURE`, `DENIED` |

## 4. 表设计

字段标记：`PK` 主键，`FK` 外键，`UQ` 唯一，`NN` 非空。

### 4.1 `users`

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| `id` | UUID | PK |
| `username` | VARCHAR(64) | NN，大小写不敏感唯一；保存规范化值 |
| `password_hash` | VARCHAR(255) | NN，仅 Argon2id 哈希 |
| `status` | VARCHAR(16) | NN，默认 `ACTIVE` |
| `is_system_account` | BOOLEAN | NN，默认 false |
| `is_deletable` | BOOLEAN | NN，系统账号固定 false |
| `username_editable` | BOOLEAN | NN，系统账号固定 false |
| `role_editable` | BOOLEAN | NN，系统账号固定 false |
| `must_change_password` | BOOLEAN | NN，系统初始账号固定初始为 true |
| `failed_login_count` | INTEGER | NN，默认 0，CHECK >= 0 |
| `locked_until` | TIMESTAMPTZ | 临时锁定截止时间 |
| `last_login_at` | TIMESTAMPTZ | 最近成功登录时间 |
| `password_changed_at` | TIMESTAMPTZ | 密码更新时间 |
| `session_version` | INTEGER | NN，默认 1；变更后旧会话失效 |
| `created_at` | TIMESTAMPTZ | NN |
| `updated_at` | TIMESTAMPTZ | NN |

索引与约束：

- `UNIQUE INDEX uq_users_username_normalized ON users (lower(username))`。
- 用户名只允许 3–64 位字母、数字、点、下划线和连字符。
- `admin01`、`admin02`、`admin03` 初始化为系统账号。

数据库触发器 `protect_system_users`：

- 禁止删除 `is_system_account = true` 的行。
- 禁止修改系统账号 `username`、`is_system_account`、`is_deletable`、`username_editable`、`role_editable`。
- 禁止把系统账号状态改为 `DISABLED`。
- 密码字段允许本人通过安全流程修改。

### 4.2 `roles`

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| `id` | SMALLINT | PK |
| `code` | VARCHAR(32) | NN, UQ |
| `name` | VARCHAR(64) | NN |
| `description` | VARCHAR(255) | |

只初始化三种固定角色。MVP 不提供新增、修改或删除角色的 API。

### 4.3 `user_roles`

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| `user_id` | UUID | PK, FK → users, ON DELETE RESTRICT |
| `role_id` | SMALLINT | PK, FK → roles, ON DELETE RESTRICT |
| `granted_by` | UUID | FK → users, ON DELETE SET NULL |
| `granted_at` | TIMESTAMPTZ | NN |

当前业务要求每个用户只有一个有效角色，额外创建 `UNIQUE(user_id)`。保留关联表便于将来扩展。

数据库触发器 `protect_system_user_roles` 禁止删除或替换系统账号的 `SYSTEM_ADMIN` 角色。

### 4.4 `auth_sessions`

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| `id` | UUID | PK |
| `user_id` | UUID | NN, FK → users, ON DELETE CASCADE |
| `token_hash` | CHAR(64) | NN, UQ；SHA-256 十六进制 |
| `session_version` | INTEGER | NN；创建时复制 users.session_version |
| `csrf_secret_hash` | CHAR(64) | NN；不保存原始 CSRF secret |
| `created_at` | TIMESTAMPTZ | NN |
| `last_seen_at` | TIMESTAMPTZ | NN |
| `expires_at` | TIMESTAMPTZ | NN |
| `revoked_at` | TIMESTAMPTZ | |
| `revoked_reason` | VARCHAR(64) | |
| `client_ip` | INET | |
| `user_agent` | VARCHAR(512) | 截断保存 |

索引：`(user_id, revoked_at)`、`expires_at`。定时或启动维护任务清理过期会话。

### 4.5 `students`

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| `id` | UUID | PK |
| `user_id` | UUID | NN, UQ, FK → users, ON DELETE RESTRICT |
| `student_no` | VARCHAR(32) | NN, UQ |
| `name` | VARCHAR(64) | NN，演示环境仅虚构数据 |
| `major` | VARCHAR(128) | NN |
| `cohort_year` | SMALLINT | NN，合理年份 CHECK |
| `class_name` | VARCHAR(64) | |
| `created_at` | TIMESTAMPTZ | NN |
| `updated_at` | TIMESTAMPTZ | NN |

### 4.6 `teachers`

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| `id` | UUID | PK |
| `user_id` | UUID | NN, UQ, FK → users, ON DELETE RESTRICT |
| `employee_no` | VARCHAR(32) | NN, UQ |
| `name` | VARCHAR(64) | NN |
| `department` | VARCHAR(128) | NN |
| `title` | VARCHAR(64) | |
| `created_at` | TIMESTAMPTZ | NN |
| `updated_at` | TIMESTAMPTZ | NN |

### 4.7 `courses`

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| `id` | UUID | PK |
| `course_code` | VARCHAR(32) | NN, UQ |
| `name` | VARCHAR(128) | NN |
| `credit` | NUMERIC(3,1) | NN，CHECK 0 < credit <= 20 |
| `total_hours` | SMALLINT | NN，CHECK 1..500 |
| `department` | VARCHAR(128) | |
| `status` | VARCHAR(16) | NN，`ACTIVE`/`ARCHIVED` |
| `created_at` | TIMESTAMPTZ | NN |
| `updated_at` | TIMESTAMPTZ | NN |

课程存在历史教学班时只允许归档，不允许硬删除。

### 4.8 `teaching_classes`

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| `id` | UUID | PK |
| `class_code` | VARCHAR(32) | NN |
| `course_id` | UUID | NN, FK → courses, ON DELETE RESTRICT |
| `teacher_id` | UUID | NN, FK → teachers, ON DELETE RESTRICT |
| `academic_year` | VARCHAR(9) | NN，如 `2026-2027` |
| `semester` | VARCHAR(16) | NN |
| `capacity` | SMALLINT | NN，CHECK > 0 |
| `status` | VARCHAR(16) | NN，`ACTIVE`/`ARCHIVED` |
| `created_at` | TIMESTAMPTZ | NN |
| `updated_at` | TIMESTAMPTZ | NN |

唯一约束：`UNIQUE(class_code, academic_year, semester)`。

MVP 按需求采用一个教学班一个主讲教师，因此对象级检查可以严格使用 `teacher_id == current_teacher.id`。

### 4.9 `enrollments`

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| `id` | UUID | PK |
| `student_id` | UUID | NN, FK → students, ON DELETE RESTRICT |
| `teaching_class_id` | UUID | NN, FK → teaching_classes, ON DELETE RESTRICT |
| `status` | VARCHAR(16) | NN，默认 `ACTIVE` |
| `enrolled_at` | TIMESTAMPTZ | NN |
| `ended_at` | TIMESTAMPTZ | |
| `created_by` | UUID | NN, FK → users, ON DELETE RESTRICT |

约束：

- MVP 使用 `UNIQUE(student_id, teaching_class_id)`，一名学生在一个教学班最多一条记录；退出时改变状态而不是插入重复行。
- 只有 `ACTIVE` 记录允许录入成绩、评语和教学评价。

### 4.10 `timetable_entries`

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| `id` | UUID | PK |
| `teaching_class_id` | UUID | NN, FK → teaching_classes, ON DELETE RESTRICT |
| `weekday` | SMALLINT | NN，CHECK 1..7 |
| `start_period` | SMALLINT | NN，CHECK 1..20 |
| `end_period` | SMALLINT | NN，CHECK >= start_period 且 <= 20 |
| `week_start` | SMALLINT | NN，CHECK 1..30 |
| `week_end` | SMALLINT | NN，CHECK >= week_start 且 <= 30 |
| `week_pattern` | VARCHAR(8) | NN，`ALL`/`ODD`/`EVEN` |
| `location` | VARCHAR(128) | NN |
| `source_import_job_id` | UUID | FK → import_jobs, ON DELETE SET NULL |
| `created_at` | TIMESTAMPTZ | NN |
| `updated_at` | TIMESTAMPTZ | NN |

唯一键用于阻止完全重复：教学班、星期、节次、周范围、单双周、地点的组合。教师/学生时间冲突由导入校验服务判断；确认前再次校验。

### 4.11 `grades`

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| `id` | UUID | PK |
| `student_id` | UUID | NN |
| `teaching_class_id` | UUID | NN |
| `usual_score` | NUMERIC(5,2) | NN，CHECK 0..100 |
| `exam_score` | NUMERIC(5,2) | NN，CHECK 0..100 |
| `final_score` | NUMERIC(5,2) | NN，CHECK 0..100 |
| `status` | VARCHAR(16) | NN，默认 `DRAFT` |
| `version` | INTEGER | NN，默认 1，CHECK > 0 |
| `created_by` | UUID | NN, FK → users, ON DELETE RESTRICT |
| `updated_by` | UUID | NN, FK → users, ON DELETE RESTRICT |
| `created_at` | TIMESTAMPTZ | NN |
| `updated_at` | TIMESTAMPTZ | NN |

约束：

- `UNIQUE(student_id, teaching_class_id)`。
- 复合外键 `(student_id, teaching_class_id)` 指向 enrollments 的唯一键。
- `final_score` 仅由后端按 `usual_score * 0.40 + exam_score * 0.60` 计算并四舍五入到两位。
- 普通业务接口不得修改 `LOCKED` 记录。
- 更新使用 `version` 乐观锁。

### 4.12 `grade_histories`

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| `id` | UUID | PK |
| `grade_id` | UUID | NN, FK → grades, ON DELETE RESTRICT |
| `from_version` / `to_version` | INTEGER | NN |
| `old_usual_score` / `new_usual_score` | NUMERIC(5,2) | |
| `old_exam_score` / `new_exam_score` | NUMERIC(5,2) | |
| `old_final_score` / `new_final_score` | NUMERIC(5,2) | |
| `old_status` / `new_status` | VARCHAR(16) | |
| `reason` | VARCHAR(500) | NN |
| `operator_id` | UUID | NN, FK → users, ON DELETE RESTRICT |
| `request_id` | UUID | NN |
| `client_ip` | INET | |
| `succeeded` | BOOLEAN | NN |
| `created_at` | TIMESTAMPTZ | NN |

该表 append-only。数据库触发器拒绝 UPDATE/DELETE。失败的修改不会创建伪造的值变更历史，而是在审计日志中记录失败；如需保留失败尝试，历史记录的 `succeeded=false` 仅由受控服务插入且新旧值相同。

### 4.13 `student_comments`

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| `id` | UUID | PK |
| `student_id` | UUID | NN |
| `teaching_class_id` | UUID | NN |
| `learning_attitude` | VARCHAR(500) | |
| `class_performance` | VARCHAR(500) | |
| `homework_completion` | VARCHAR(500) | |
| `comment` | VARCHAR(2000) | NN |
| `version` | INTEGER | NN，默认 1 |
| `created_by` | UUID | NN, FK → users |
| `updated_by` | UUID | NN, FK → users |
| `created_at` | TIMESTAMPTZ | NN |
| `updated_at` | TIMESTAMPTZ | NN |

约束：

- `UNIQUE(student_id, teaching_class_id)`。
- 复合外键指向有效选课业务键。
- HTML 按纯文本处理；后端拒绝危险控制字符并做长度限制，前端只用文本绑定渲染。

### 4.14 `student_comment_histories`

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| `id` | UUID | PK |
| `student_comment_id` | UUID | NN, FK → student_comments, ON DELETE RESTRICT |
| `old_content` | JSONB | NN，字段白名单快照 |
| `new_content` | JSONB | NN，字段白名单快照 |
| `reason` | VARCHAR(500) | NN |
| `operator_id` | UUID | NN, FK → users, ON DELETE RESTRICT |
| `request_id` | UUID | NN |
| `created_at` | TIMESTAMPTZ | NN |

该表 append-only，数据库拒绝 UPDATE/DELETE。

### 4.15 `evaluation_periods`

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| `id` | UUID | PK |
| `academic_year` | VARCHAR(9) | NN |
| `semester` | VARCHAR(16) | NN |
| `opens_at` | TIMESTAMPTZ | NN |
| `closes_at` | TIMESTAMPTZ | NN，CHECK > opens_at |
| `status` | VARCHAR(16) | NN |
| `created_by` | UUID | NN, FK → users |
| `created_at` | TIMESTAMPTZ | NN |
| `updated_at` | TIMESTAMPTZ | NN |

唯一约束：`UNIQUE(academic_year, semester)`。服务同时校验状态与服务器时间，不能相信前端时间。

### 4.16 `teaching_evaluations`

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| `id` | UUID | PK |
| `evaluation_period_id` | UUID | NN, FK → evaluation_periods |
| `student_id` | UUID | NN |
| `teaching_class_id` | UUID | NN |
| `rating` | SMALLINT | NN，CHECK 1..5 |
| `teaching_attitude` | SMALLINT | NN，CHECK 1..5 |
| `teaching_content` | SMALLINT | NN，CHECK 1..5 |
| `teaching_method` | SMALLINT | NN，CHECK 1..5 |
| `comment` | VARCHAR(2000) | |
| `status` | VARCHAR(16) | NN |
| `submitted_at` | TIMESTAMPTZ | |
| `updated_at` | TIMESTAMPTZ | NN |

约束：

- `UNIQUE(student_id, teaching_class_id)`。
- 复合外键指向 enrollments，服务再验证状态为 `ACTIVE`。
- 截止后或 `LOCKED` 后不得修改。
- 教师查询使用不含学生标识的专用 Schema 和 SELECT 投影。

### 4.17 `import_jobs`

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| `id` | UUID | PK |
| `import_type` | VARCHAR(16) | NN |
| `status` | VARCHAR(16) | NN |
| `original_filename` | VARCHAR(255) | NN，清理路径字符 |
| `file_sha256` | CHAR(64) | NN |
| `file_size` | BIGINT | NN |
| `total_rows` / `valid_rows` / `error_rows` | INTEGER | NN，默认 0 |
| `created_by` | UUID | NN, FK → users |
| `created_at` | TIMESTAMPTZ | NN |
| `validated_at` | TIMESTAMPTZ | |
| `confirmed_at` | TIMESTAMPTZ | |
| `completed_at` | TIMESTAMPTZ | |
| `version` | INTEGER | NN，默认 1 |

文件原文不长期存入数据库。开发环境可使用受限临时目录；解析完成后删除上传临时文件。

### 4.18 `import_staging_rows`

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| `id` | UUID | PK |
| `job_id` | UUID | NN, FK → import_jobs, ON DELETE CASCADE |
| `row_number` | INTEGER | NN，CHECK >= 2 |
| `normalized_data` | JSONB | NN，仅白名单字段 |
| `row_hash` | CHAR(64) | NN |
| `is_valid` | BOOLEAN | NN |
| `created_at` | TIMESTAMPTZ | NN |

唯一约束：`UNIQUE(job_id, row_number)`。正式导入完成后可按保留策略清理暂存行，但保留 job 统计与 error 报告。

### 4.19 `import_errors`

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| `id` | UUID | PK |
| `job_id` | UUID | NN, FK → import_jobs, ON DELETE CASCADE |
| `row_number` | INTEGER | |
| `field_name` | VARCHAR(64) | |
| `error_code` | VARCHAR(64) | NN |
| `message` | VARCHAR(500) | NN，不包含堆栈 |
| `created_at` | TIMESTAMPTZ | NN |

索引：`(job_id, row_number)`。

### 4.20 `audit_logs`

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| `id` | UUID | PK |
| `request_id` | UUID | NN |
| `actor_user_id` | UUID | FK → users, ON DELETE RESTRICT；未登录可为空 |
| `actor_role` | VARCHAR(32) | |
| `action` | VARCHAR(64) | NN |
| `target_type` | VARCHAR(64) | |
| `target_id` | VARCHAR(64) | |
| `request_method` | VARCHAR(8) | NN |
| `request_path` | VARCHAR(512) | NN，移除敏感查询参数 |
| `result` | VARCHAR(16) | NN |
| `status_code` | SMALLINT | NN |
| `old_data` | JSONB | 字段白名单、脱敏 |
| `new_data` | JSONB | 字段白名单、脱敏 |
| `client_ip` | INET | |
| `user_agent` | VARCHAR(512) | 截断保存 |
| `occurred_at` | TIMESTAMPTZ | NN |

索引：

- `(actor_user_id, occurred_at DESC)`
- `(action, occurred_at DESC)`
- `(target_type, target_id, occurred_at DESC)`
- `occurred_at DESC`

表为 append-only；触发器拒绝 UPDATE/DELETE。应用账号无 TRUNCATE 权限。

### 4.21 `login_logs`

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| `id` | UUID | PK |
| `request_id` | UUID | NN |
| `user_id` | UUID | FK → users, ON DELETE RESTRICT，可为空 |
| `username_attempt` | VARCHAR(64) | 规范化后记录，按保留策略脱敏 |
| `result` | VARCHAR(16) | NN，`SUCCESS`/`FAILURE`/`LOCKED` |
| `failure_code` | VARCHAR(64) | 不区分“用户不存在/密码错误”给客户端 |
| `client_ip` | INET | |
| `user_agent` | VARCHAR(512) | |
| `occurred_at` | TIMESTAMPTZ | NN |

索引：`(username_attempt, occurred_at DESC)`、`(client_ip, occurred_at DESC)`。

## 5. 关键跨表约束

| 业务规则 | 数据库层 | 应用层 |
|---|---|---|
| 用户名/学号/工号/课程号唯一 | UNIQUE | 友好冲突提示 |
| 学生只在教学班存在一次 | UNIQUE | 导入预检 |
| 成绩 0–100 | CHECK | Pydantic Decimal 校验 |
| 一生一班一条当前成绩 | UNIQUE | Service 幂等处理 |
| 成绩来自真实选课 | 复合 FK | 校验 enrollment.status |
| 最终成绩由后端计算 | 不向普通仓储暴露单独修改 | Service 计算 |
| 锁定成绩不可改 | 更新触发器可选保护 + 受控数据库函数 | Service 状态检查 |
| 系统账号不可删除/改名/降权/禁用 | 触发器 | Service 校验 |
| 历史和审计不可改删 | 触发器 + 数据库权限 | 不提供 API |
| 评价必须来自选课学生 | 复合 FK | 评价周期和选课状态检查 |
| 导入不能部分写入 | 事务 | 确认前全量复检 |

## 6. 删除策略

MVP 不提供业务数据硬删除接口，采用禁用、归档或状态变更：

| 主数据 | 策略 |
|---|---|
| 系统账号 | 永不删除 |
| 普通用户 | 禁用；未来删除功能也必须在无历史引用时才允许 |
| 学生/教师 | 禁用关联账号；档案保留 |
| 课程/教学班 | 归档 |
| 选课 | 改为 `DROPPED` |
| 成绩/评语/评价 | 保留，不硬删除 |
| 历史/审计 | 应用层不可删除，按独立运维保留策略归档 |
| 暂存导入行 | Job 完成并超过保留期后由运维任务清理 |

任何外键到成绩、历史、评价和审计的路径都不得通过级联删除破坏历史。

## 7. 并发与事务

- 修改成绩、修改教师评语：`SELECT ... FOR UPDATE` + `version` 条件更新 + 历史插入 + 审计插入，单一事务。
- 确认导入：锁定 import_job，验证 `status=READY` 和版本号，全量复检，单一事务写正式表。
- 禁用用户、重置密码：用户变更、`session_version + 1`、吊销会话、审计，单一事务。
- 提交评价：唯一约束处理并发重复提交，周期状态和服务器时间在事务内复查。

## 8. 数据库账号

至少分离：

- `campus_migrator`：仅部署迁移使用，可执行 DDL。
- `campus_app`：应用运行使用，非超级用户，只拥有业务所需 SELECT/INSERT/UPDATE；对不可变表无 UPDATE/DELETE/TRUNCATE。
- `campus_readonly`：可选，只读排障或报表账号。

应用绝不使用 PostgreSQL 超级管理员账号。生产凭据仅通过 Secret/环境变量注入。

