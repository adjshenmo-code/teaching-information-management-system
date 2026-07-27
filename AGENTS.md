# 项目协作约定

- 后端业务查询只使用 SQLAlchemy ORM 或参数化 SQL。
- 新增受保护接口时，同时补充角色检查、对象范围检查、审计事件和自动化测试。
- 不提交 `.env`、真实学生信息、口令、Cookie、令牌或数据库备份。
- 系统管理员保护、成绩历史、评语历史和审计日志不得通过普通业务接口绕过或删除。
- 前端菜单可按角色隐藏，但安全边界始终以后端授权结果为准。
- 修改数据库模型时，同步更新 Alembic、`docs/DATABASE.md` 和测试。

## 验证命令

```powershell
cd backend
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
..\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -q
..\.venv\Scripts\ruff.exe check --no-cache app scripts tests

cd ..\frontend
node node_modules\vue-tsc\bin\vue-tsc.js -b
node node_modules\vitest\vitest.mjs run
node node_modules\vite\bin\vite.js build
```
