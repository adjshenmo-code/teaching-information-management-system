# API 接口设计

## 1. 通用约定

- 基础路径：`/api/v1`
- 内容类型：除文件上传外使用 `application/json`
- 文件上传：`multipart/form-data`
- 标识符：UUID
- 时间：ISO 8601 + UTC 偏移
- 分页：`page` 默认 1，`page_size` 默认 20，最大 100
- 排序：每个接口使用显式白名单映射，不接受任意数据库字段名
- 会话：`campus_session` HttpOnly Cookie
- CSRF：状态变更请求携带 `X-CSRF-Token` 请求头
- 请求追踪：客户端可发送 `X-Request-ID`；后端校验为 UUID，否则生成新值

返回体遵循 [架构文档](ARCHITECTURE.md) 的统一结构。API 不返回密码哈希、会话哈希、CSRF secret、学生匿名评价身份或内部异常堆栈。

### 1.1 条件请求和并发

成绩、教师评语、导入任务等并发敏感修改在请求体中提交 `version`。版本不一致返回：

```json
{
  "error": {
    "code": "VERSION_CONFLICT",
    "message": "数据已被其他操作更新，请刷新后重试",
    "details": []
  },
  "request_id": "uuid"
}
```

HTTP 状态码为 409。

### 1.2 强制首次改密

当 `must_change_password=true` 时，除以下接口外均返回 403 `PASSWORD_CHANGE_REQUIRED`：

- `GET /auth/me`
- `GET /auth/csrf`
- `POST /auth/change-password`
- `POST /auth/logout`

## 2. 健康检查

| 方法 | 路径 | 认证 | 说明 |
|---|---|---:|---|
| GET | `/health/live` | 否 | 进程存活，不暴露依赖详情 |
| GET | `/health/ready` | 否 | 检查数据库可用，返回最少信息 |

## 3. 认证接口

| 方法 | 路径 | 认证 | 说明 | 主要审计 |
|---|---|---:|---|---|
| GET | `/auth/csrf` | 否 | 获取/轮换 CSRF 令牌 | — |
| POST | `/auth/login` | 否 | 用户名密码登录；限流、失败锁定 | `LOGIN_SUCCESS` / `LOGIN_FAILED` |
| POST | `/auth/logout` | 是 | 吊销当前会话并清 Cookie | `LOGOUT` |
| GET | `/auth/me` | 是 | 当前用户、角色、菜单能力、是否强制改密 | — |
| POST | `/auth/change-password` | 是 | 校验旧密码，修改本人密码，吊销其他会话 | `CHANGE_PASSWORD` |

登录请求：

```json
{
  "username": "teacher01",
  "password": "not-logged-or-echoed"
}
```

登录失败统一返回“用户名或密码错误”，不区分用户是否存在、账号是否被禁用或密码错误。账号锁定时响应可提示稍后重试，但不泄露更多账户信息。

## 4. 管理员：仪表盘

前缀 `/admin`，仅 `SYSTEM_ADMIN`。

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/admin/dashboard/summary` | 用户、课程、教学班、导入和审计概览 |
| GET | `/admin/dashboard/activity` | 最近脱敏操作趋势 |

## 5. 管理员：用户与档案

| 方法 | 路径 | 说明 | 关键规则 |
|---|---|---|---|
| GET | `/admin/users` | 分页查询用户 | 筛选白名单：role/status/keyword |
| GET | `/admin/users/{user_id}` | 用户与角色/档案详情 | 不返回认证敏感字段 |
| POST | `/admin/users/teachers` | 创建教师账号和档案 | 单一事务，默认强制改密 |
| POST | `/admin/users/students` | 创建学生账号和档案 | 单一事务，默认强制改密 |
| PATCH | `/admin/users/{user_id}` | 修改普通账号可编辑字段 | 系统账号用户名等字段 403 |
| PUT | `/admin/users/{user_id}/status` | 启用或禁用 | 系统账号禁用 403；禁用时吊销会话 |
| POST | `/admin/users/{user_id}/reset-password` | 重置普通账号密码 | 系统账号 403；不把密码写日志 |
| GET | `/admin/teachers` | 分页教师档案 | 全校 |
| GET | `/admin/students` | 分页学生档案 | 全校 |

MVP 不提供删除用户或修改角色的 HTTP 接口，因此系统管理员不存在可被 API 删除或降权的路径。数据库仍设置触发器抵御脚本、迁移错误或未来接口绕过。

创建教师示例：

```json
{
  "username": "teacher01",
  "initial_password": "provided-through-secure-admin-form",
  "employee_no": "T2026001",
  "name": "林知远",
  "department": "计算机学院",
  "title": "讲师"
}
```

响应永不回显 `initial_password`。

## 6. 管理员：用户导入

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/admin/imports/users` | 上传教师或学生 `.xlsx`，生成导入任务 |
| GET | `/admin/imports/{job_id}` | 查看任务统计和状态 |
| GET | `/admin/imports/{job_id}/errors` | 分页查看行号、字段和错误原因 |
| POST | `/admin/imports/{job_id}/confirm` | 版本校验后事务写入正式表 |
| POST | `/admin/imports/{job_id}/cancel` | 取消未提交任务 |

上传参数包含 `import_type=TEACHERS|STUDENTS`。`confirm` 请求：

```json
{
  "version": 1
}
```

只有 `READY` 且错误数为 0 的任务可以确认。

## 7. 管理员：课程与教学班

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/admin/courses` | 分页/筛选课程 |
| POST | `/admin/courses` | 创建课程 |
| GET | `/admin/courses/{course_id}` | 课程详情 |
| PATCH | `/admin/courses/{course_id}` | 修改课程 |
| POST | `/admin/courses/{course_id}/archive` | 归档课程 |
| GET | `/admin/teaching-classes` | 分页/筛选教学班 |
| POST | `/admin/teaching-classes` | 创建教学班 |
| GET | `/admin/teaching-classes/{class_id}` | 教学班详情 |
| PATCH | `/admin/teaching-classes/{class_id}` | 修改教学班 |
| PUT | `/admin/teaching-classes/{class_id}/teacher` | 分配/更换教师 |
| GET | `/admin/teaching-classes/{class_id}/students` | 查看班内学生 |
| POST | `/admin/teaching-classes/{class_id}/students` | 批量分配学生 |
| DELETE | `/admin/teaching-classes/{class_id}/students/{student_id}` | 将选课状态改为 DROPPED，不硬删历史 |
| POST | `/admin/teaching-classes/{class_id}/archive` | 归档教学班 |

更换已有成绩/课表的任课教师属于高风险操作，需要确认字段和原因，并写完整审计。

## 8. 管理员：课表与课表导入

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/admin/timetable` | 全校课表查询 |
| POST | `/admin/imports/timetable` | 上传 `.xlsx` 并执行暂存校验 |
| GET | `/admin/imports/{job_id}` | 任务状态与校验摘要 |
| GET | `/admin/imports/{job_id}/errors` | 精确错误列表 |
| GET | `/admin/imports/{job_id}/preview` | 分页预览规范化暂存行 |
| POST | `/admin/imports/{job_id}/confirm` | 重新校验并事务写入 |
| POST | `/admin/imports/{job_id}/cancel` | 取消未提交任务 |

`/admin/imports/{job_id}` 根据 job 的 `import_type` 工作，后端拒绝跨类型确认。

上传安全：

- 最大文件大小由配置限制，默认 5 MiB。
- 同时验证扩展名、MIME、ZIP 魔数和 openpyxl 可解析性。
- 使用 `read_only=True`、`data_only=False`，拒绝公式单元格、外部链接、宏和超长内容。
- 限制工作表数、行数、列数和总单元格数，防止资源耗尽。

## 9. 管理员：成绩、评价与审计

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/admin/grades` | 全校成绩分页查询 |
| GET | `/admin/grades/{grade_id}` | 成绩详情 |
| POST | `/admin/grades/{grade_id}/lock` | 锁定已发布成绩 |
| GET | `/admin/grades/{grade_id}/history` | 成绩完整历史 |
| GET | `/admin/student-comments` | 查看教师对学生评语 |
| GET | `/admin/student-comments/{comment_id}/history` | 评语历史 |
| GET | `/admin/evaluations/summary` | 按课程/教师/学期聚合评价 |
| GET | `/admin/evaluations/comments` | 脱敏评价内容 |
| GET | `/admin/evaluation-periods` | 评价周期列表 |
| POST | `/admin/evaluation-periods` | 创建评价周期 |
| PATCH | `/admin/evaluation-periods/{period_id}` | 修改未结束周期 |
| POST | `/admin/evaluation-periods/{period_id}/close` | 关闭并锁定评价 |
| GET | `/admin/audit-logs` | 审计日志筛选和分页 |
| GET | `/admin/audit-logs/{log_id}` | 脱敏审计详情 |
| GET | `/admin/login-logs` | 登录事件分页 |
| GET | `/admin/imports` | 全部导入任务 |

不提供审计日志、登录日志、成绩历史和评语历史的 UPDATE/DELETE 接口。

## 10. 教师接口

前缀 `/teacher`，仅 `TEACHER`。所有班级查询必须包含当前教师 ID。

### 10.1 仪表盘与教学班

| 方法 | 路径 | 说明 | 数据范围 |
|---|---|---|---|
| GET | `/teacher/dashboard/summary` | 本人教学概览 | 任课 |
| GET | `/teacher/me/classes` | 本人教学班 | 任课 |
| GET | `/teacher/me/classes/{class_id}` | 教学班详情 | 任课，否则统一 403 |
| GET | `/teacher/me/classes/{class_id}/students` | 班内学生 | 任课，否则统一 403 |
| GET | `/teacher/me/timetable` | 本人课表 | 任课 |

### 10.2 成绩

| 方法 | 路径 | 说明 | 关键规则 |
|---|---|---|---|
| GET | `/teacher/me/classes/{class_id}/grades` | 教学班成绩列表 | 任课 |
| POST | `/teacher/me/classes/{class_id}/grades` | 为已选学生新建成绩 | 后端计算 final |
| PATCH | `/teacher/me/classes/{class_id}/grades/{grade_id}` | 修改成绩 | reason + version，非 LOCKED |
| POST | `/teacher/me/classes/{class_id}/grades/{grade_id}/publish` | 发布一条草稿成绩 | 校验任课范围、版本并写入状态历史 |
| GET | `/teacher/me/grade-history` | 本人操作产生的历史 | 可按班级筛选 |
| GET | `/teacher/me/classes/{class_id}/grades/{grade_id}/history` | 单条成绩历史 | 任课 |

新建成绩请求：

```json
{
  "student_id": "uuid",
  "usual_score": "86.50",
  "exam_score": "91.00"
}
```

教师端允许提交 `student_id` 是因为它是教学班内操作目标，不是当前登录身份；后端仍需验证该学生属于当前教师的该教学班。

修改成绩请求：

```json
{
  "usual_score": "88.00",
  "exam_score": "92.00",
  "reason": "复核试卷后更正加分项",
  "version": 2
}
```

请求体不接受 `final_score`、`teacher_id` 或 `teaching_class_id`。

### 10.3 教师对学生评语

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/teacher/me/student-comments` | 本人任课范围评语 |
| POST | `/teacher/me/classes/{class_id}/student-comments` | 为班内学生创建评语 |
| PATCH | `/teacher/me/classes/{class_id}/student-comments/{comment_id}` | 修改本人评语，必须 reason/version |
| GET | `/teacher/me/classes/{class_id}/student-comments/{comment_id}/history` | 查看历史 |

### 10.4 匿名教学评价

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/teacher/me/evaluations/summary` | 本人课程聚合评分 |
| GET | `/teacher/me/classes/{class_id}/evaluations` | 本人教学班匿名评价 |

教师响应 Schema 不包含 `student_id`、姓名、学号、用户 ID、IP 或可用于关联学生身份的审计字段。

## 11. 学生接口

前缀 `/student`，仅 `STUDENT`。接口不接收用于决定查询对象的学生 ID。

### 11.1 仪表盘与个人数据

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/student/dashboard/summary` | 本人课程、成绩、待评价摘要 |
| GET | `/student/me/timetable` | 本人有效选课课表 |
| GET | `/student/me/grades` | 本人成绩 |
| GET | `/student/me/grades/{grade_id}` | 本人成绩详情；不属于本人统一 403 |
| GET | `/student/me/comments` | 教师对本人的评语 |

### 11.2 教学评价

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/student/me/evaluations` | 本人可评价课程与提交状态 |
| POST | `/student/me/evaluations` | 创建草稿或直接提交 |
| PATCH | `/student/me/evaluations/{evaluation_id}` | 开放期内修改本人未锁定评价 |
| POST | `/student/me/evaluations/{evaluation_id}/submit` | 提交评价 |

创建请求：

```json
{
  "teaching_class_id": "uuid",
  "rating": 5,
  "teaching_attitude": 5,
  "teaching_content": 4,
  "teaching_method": 5,
  "comment": "课程结构清晰，课堂练习很有帮助。",
  "submit": true
}
```

服务端依次检查：当前学生 → 有效选课 → 评价周期开放 → 未存在另一有效评价 → 内容和评分合法。

## 12. 筛选与排序白名单

示例：

| 接口 | 可筛选 | 可排序 |
|---|---|---|
| 用户 | `role`, `status`, `keyword` | `username`, `created_at`, `last_login_at` |
| 课程 | `status`, `department`, `keyword` | `course_code`, `name`, `created_at` |
| 教学班 | `academic_year`, `semester`, `teacher_id`, `course_id`, `status` | `class_code`, `created_at` |
| 成绩 | `class_id`, `course_id`, `status`, `student_no` | `final_score`, `updated_at` |
| 审计 | `actor_id`, `action`, `result`, `date_from`, `date_to` | `occurred_at` |

查询参数到 SQLAlchemy 列对象使用静态字典映射。未知字段返回 422，绝不拼接到 SQL。

## 13. 审计事件映射

| 接口类别 | 事件 |
|---|---|
| 登录/登出 | `LOGIN_SUCCESS`, `LOGIN_FAILED`, `LOGOUT` |
| 用户操作 | `CREATE_USER`, `DISABLE_USER`, `ENABLE_USER`, `RESET_PASSWORD`, `IMPORT_USERS` |
| 课表 | `IMPORT_TIMETABLE`, `VIEW_TIMETABLE` |
| 成绩 | `VIEW_GRADES`, `CREATE_GRADE`, `UPDATE_GRADE`, `VIEW_GRADE_HISTORY` |
| 教师评语 | `CREATE_STUDENT_COMMENT`, `UPDATE_STUDENT_COMMENT` |
| 教学评价 | `SUBMIT_TEACHING_EVALUATION`, `UPDATE_TEACHING_EVALUATION` |
| 越权 | `ACCESS_DENIED` |
| 导出（后续） | `EXPORT_DATA` |

查询审计只记录查询类型、操作者、时间、筛选字段名称、结果数量和状态，不记录完整成绩列表或敏感评价正文。

## 14. 非目标接口

阶段 1 明确不设计以下 API：

- 选课、退课审批和抢课。
- 自动排课。
- 缴费、宿舍、招生和学籍异动。
- 删除审计或历史记录。
- 学生指定任意 `student_id` 查询个人数据。
- 教师查询匿名评价者身份。
- 管理员伪造学生评价。
