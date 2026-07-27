# 完整项目目录蓝图

## 1. 说明

当前工作区根目录即逻辑项目根目录 `campus-academic-system/`。阶段 1 只创建设计文档，不提前生成不可验证的业务代码。阶段 2 起按以下蓝图逐步创建文件；未到对应阶段的目录不使用空壳实现冒充完成功能。

```text
campus-academic-system/
├─ frontend/
│  ├─ public/
│  │  └─ favicon.svg
│  ├─ src/
│  │  ├─ api/
│  │  │  ├─ client.ts
│  │  │  ├─ auth.ts
│  │  │  ├─ admin/
│  │  │  │  ├─ users.ts
│  │  │  │  ├─ courses.ts
│  │  │  │  ├─ teaching-classes.ts
│  │  │  │  ├─ timetable.ts
│  │  │  │  ├─ grades.ts
│  │  │  │  ├─ evaluations.ts
│  │  │  │  ├─ audits.ts
│  │  │  │  └─ imports.ts
│  │  │  ├─ teacher/
│  │  │  │  ├─ classes.ts
│  │  │  │  ├─ grades.ts
│  │  │  │  ├─ comments.ts
│  │  │  │  └─ evaluations.ts
│  │  │  └─ student/
│  │  │     ├─ timetable.ts
│  │  │     ├─ grades.ts
│  │  │     ├─ comments.ts
│  │  │     └─ evaluations.ts
│  │  ├─ assets/
│  │  │  ├─ styles/
│  │  │  │  ├─ tokens.css
│  │  │  │  ├─ base.css
│  │  │  │  └─ element-overrides.css
│  │  │  └─ images/
│  │  ├─ components/
│  │  │  ├─ common/
│  │  │  │  ├─ AppPageHeader.vue
│  │  │  │  ├─ DataTable.vue
│  │  │  │  ├─ EmptyState.vue
│  │  │  │  ├─ ErrorState.vue
│  │  │  │  ├─ LoadingSkeleton.vue
│  │  │  │  └─ StatusTag.vue
│  │  │  ├─ grades/
│  │  │  │  ├─ GradeEditor.vue
│  │  │  │  └─ GradeHistoryDrawer.vue
│  │  │  ├─ imports/
│  │  │  │  ├─ ExcelUpload.vue
│  │  │  │  └─ ImportErrorTable.vue
│  │  │  └─ timetable/
│  │  │     └─ TimetableGrid.vue
│  │  ├─ layouts/
│  │  │  ├─ AuthLayout.vue
│  │  │  └─ AppLayout.vue
│  │  ├─ router/
│  │  │  ├─ index.ts
│  │  │  ├─ guards.ts
│  │  │  └─ routes/
│  │  │     ├─ public.ts
│  │  │     ├─ admin.ts
│  │  │     ├─ teacher.ts
│  │  │     └─ student.ts
│  │  ├─ stores/
│  │  │  ├─ auth.ts
│  │  │  └─ app.ts
│  │  ├─ types/
│  │  │  ├─ api.ts
│  │  │  ├─ auth.ts
│  │  │  ├─ academic.ts
│  │  │  └─ audit.ts
│  │  ├─ utils/
│  │  │  ├─ errors.ts
│  │  │  ├─ format.ts
│  │  │  └─ validators.ts
│  │  ├─ views/
│  │  │  ├─ public/
│  │  │  │  ├─ LoginView.vue
│  │  │  │  ├─ ForbiddenView.vue
│  │  │  │  └─ NotFoundView.vue
│  │  │  ├─ admin/
│  │  │  │  ├─ DashboardView.vue
│  │  │  │  ├─ UsersView.vue
│  │  │  │  ├─ UserImportView.vue
│  │  │  │  ├─ CoursesView.vue
│  │  │  │  ├─ TeachingClassesView.vue
│  │  │  │  ├─ TimetableView.vue
│  │  │  │  ├─ TimetableImportView.vue
│  │  │  │  ├─ GradesView.vue
│  │  │  │  ├─ EvaluationsView.vue
│  │  │  │  ├─ AuditLogsView.vue
│  │  │  │  └─ ImportJobsView.vue
│  │  │  ├─ teacher/
│  │  │  │  ├─ DashboardView.vue
│  │  │  │  ├─ ClassesView.vue
│  │  │  │  ├─ ClassStudentsView.vue
│  │  │  │  ├─ ClassGradesView.vue
│  │  │  │  ├─ StudentCommentsView.vue
│  │  │  │  ├─ EvaluationsView.vue
│  │  │  │  └─ GradeHistoryView.vue
│  │  │  └─ student/
│  │  │     ├─ DashboardView.vue
│  │  │     ├─ TimetableView.vue
│  │  │     ├─ GradesView.vue
│  │  │     ├─ CommentsView.vue
│  │  │     └─ EvaluationsView.vue
│  │  ├─ App.vue
│  │  ├─ env.d.ts
│  │  └─ main.ts
│  ├─ tests/
│  │  ├─ unit/
│  │  └─ e2e/
│  ├─ .dockerignore
│  ├─ Dockerfile
│  ├─ index.html
│  ├─ package.json
│  ├─ tsconfig.json
│  ├─ vite.config.ts
│  └─ vitest.config.ts
├─ backend/
│  ├─ alembic/
│  │  ├─ versions/
│  │  ├─ env.py
│  │  └─ script.py.mako
│  ├─ app/
│  │  ├─ core/
│  │  │  ├─ config.py
│  │  │  ├─ errors.py
│  │  │  ├─ middleware.py
│  │  │  ├─ pagination.py
│  │  │  ├─ rate_limit.py
│  │  │  ├─ request_context.py
│  │  │  ├─ responses.py
│  │  │  └─ security_headers.py
│  │  ├─ auth/
│  │  │  ├─ models.py
│  │  │  ├─ repository.py
│  │  │  ├─ router.py
│  │  │  ├─ schemas.py
│  │  │  ├─ service.py
│  │  │  ├─ dependencies.py
│  │  │  ├─ password.py
│  │  │  └─ session.py
│  │  ├─ users/
│  │  │  ├─ models.py
│  │  │  ├─ repository.py
│  │  │  ├─ router.py
│  │  │  ├─ schemas.py
│  │  │  ├─ service.py
│  │  │  └─ permissions.py
│  │  ├─ students/
│  │  │  ├─ models.py
│  │  │  ├─ repository.py
│  │  │  ├─ router.py
│  │  │  ├─ schemas.py
│  │  │  └─ service.py
│  │  ├─ teachers/
│  │  │  ├─ models.py
│  │  │  ├─ repository.py
│  │  │  ├─ router.py
│  │  │  ├─ schemas.py
│  │  │  └─ service.py
│  │  ├─ courses/
│  │  │  ├─ models.py
│  │  │  ├─ repository.py
│  │  │  ├─ router.py
│  │  │  ├─ schemas.py
│  │  │  └─ service.py
│  │  ├─ teaching_classes/
│  │  │  ├─ models.py
│  │  │  ├─ repository.py
│  │  │  ├─ router.py
│  │  │  ├─ schemas.py
│  │  │  ├─ service.py
│  │  │  └─ permissions.py
│  │  ├─ enrollments/
│  │  │  ├─ models.py
│  │  │  ├─ repository.py
│  │  │  ├─ router.py
│  │  │  ├─ schemas.py
│  │  │  └─ service.py
│  │  ├─ timetables/
│  │  │  ├─ models.py
│  │  │  ├─ repository.py
│  │  │  ├─ router.py
│  │  │  ├─ schemas.py
│  │  │  ├─ service.py
│  │  │  └─ permissions.py
│  │  ├─ grades/
│  │  │  ├─ models.py
│  │  │  ├─ repository.py
│  │  │  ├─ router.py
│  │  │  ├─ schemas.py
│  │  │  ├─ service.py
│  │  │  ├─ calculator.py
│  │  │  └─ permissions.py
│  │  ├─ student_comments/
│  │  │  ├─ models.py
│  │  │  ├─ repository.py
│  │  │  ├─ router.py
│  │  │  ├─ schemas.py
│  │  │  ├─ service.py
│  │  │  └─ permissions.py
│  │  ├─ teaching_evaluations/
│  │  │  ├─ models.py
│  │  │  ├─ repository.py
│  │  │  ├─ router.py
│  │  │  ├─ schemas.py
│  │  │  ├─ service.py
│  │  │  └─ permissions.py
│  │  ├─ imports/
│  │  │  ├─ models.py
│  │  │  ├─ repository.py
│  │  │  ├─ router.py
│  │  │  ├─ schemas.py
│  │  │  ├─ service.py
│  │  │  ├─ excel_reader.py
│  │  │  ├─ user_validator.py
│  │  │  └─ timetable_validator.py
│  │  ├─ audit/
│  │  │  ├─ models.py
│  │  │  ├─ repository.py
│  │  │  ├─ router.py
│  │  │  ├─ schemas.py
│  │  │  ├─ service.py
│  │  │  ├─ actions.py
│  │  │  └─ sanitizer.py
│  │  ├─ database/
│  │  │  ├─ base.py
│  │  │  ├─ session.py
│  │  │  ├─ transaction.py
│  │  │  └─ model_registry.py
│  │  ├─ api.py
│  │  └─ main.py
│  ├─ tests/
│  │  ├─ factories/
│  │  ├─ integration/
│  │  │  ├─ test_auth.py
│  │  │  ├─ test_permissions.py
│  │  │  ├─ test_system_accounts.py
│  │  │  ├─ test_timetables.py
│  │  │  ├─ test_grades.py
│  │  │  ├─ test_comments.py
│  │  │  ├─ test_evaluations.py
│  │  │  ├─ test_imports.py
│  │  │  └─ test_audit.py
│  │  ├─ security/
│  │  │  ├─ test_sql_injection.py
│  │  │  ├─ test_xss.py
│  │  │  ├─ test_csrf.py
│  │  │  └─ test_upload_security.py
│  │  ├─ unit/
│  │  └─ conftest.py
│  ├─ .dockerignore
│  ├─ alembic.ini
│  ├─ Dockerfile
│  ├─ pyproject.toml
│  └─ README.md
├─ deploy/
│  ├─ nginx/
│  │  ├─ nginx.conf
│  │  └─ conf.d/
│  │     ├─ default.conf
│  │     └─ default-ssl.conf.example
│  ├─ postgres/
│  │  └─ init-roles.sql
│  ├─ backend-entrypoint.sh
│  └─ docker-compose.production.yml
├─ docs/
│  ├─ ARCHITECTURE.md
│  ├─ DATABASE.md
│  ├─ API.md
│  ├─ SECURITY.md
│  ├─ PERMISSION_MATRIX.md
│  ├─ TESTING.md
│  ├─ PROJECT_STRUCTURE.md
│  └─ DEVELOPMENT_PLAN.md
├─ screenshots/
│  ├─ admin/
│  ├─ teacher/
│  └─ student/
├─ scripts/
│  ├─ seed_demo.py
│  ├─ init_system_admins.py
│  ├─ check_production_config.py
│  └─ create_import_templates.py
├─ .github/
│  └─ workflows/
│     └─ ci.yml
├─ .env.example
├─ .gitignore
├─ AGENTS.md
├─ compose.yaml
├─ LICENSE
└─ README.md
```

## 2. 结构调整说明

需求草案将 Compose 文件放在 `deploy/`。最终蓝图在根目录使用 `compose.yaml` 作为本地和演示环境的标准入口，从而可以直接运行：

```bash
docker compose up -d --build
```

`deploy/docker-compose.production.yml` 只保存生产覆盖配置，配合：

```bash
docker compose -f compose.yaml -f deploy/docker-compose.production.yml up -d --build
```

这样既保留部署配置目录，又避免复制两份容易漂移的完整 Compose 文件。

## 3. 文件职责约束

- `AGENTS.md`：记录未来实现者必须遵守的阶段门禁、安全约束和测试命令。
- `.env.example`：只含变量名、安全示例和说明，不包含有效 Secret。
- `scripts/init_system_admins.py`：幂等初始化三个系统管理员，密码从环境读取。
- `scripts/seed_demo.py`：只生成虚构演示数据，显式拒绝 production 环境。
- `screenshots/`：阶段 10 验收后放真实运行截图，不放概念图冒充。
- `deploy/postgres/init-roles.sql`：只负责最小权限数据库角色，不保存密码。
- 模块的 `models.py` 只定义本模块拥有的表；跨模块关系通过字符串或统一 registry 解决导入顺序。
- 测试文件与被测模块同步创建，不在项目尾声一次性补写。

