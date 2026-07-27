import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import AppLayout from '@/layouts/AppLayout.vue'
import LoginView from '@/views/LoginView.vue'
import PasswordChangeView from '@/views/PasswordChangeView.vue'
import AdminDashboard from '@/views/admin/AdminDashboard.vue'
import UsersView from '@/views/admin/UsersView.vue'
import ResourceView from '@/views/ResourceView.vue'
import ImportView from '@/views/admin/ImportView.vue'
import TeacherDashboard from '@/views/teacher/TeacherDashboard.vue'
import TeacherClasses from '@/views/teacher/TeacherClasses.vue'
import TeacherGrades from '@/views/teacher/TeacherGrades.vue'
import TeacherComments from '@/views/teacher/TeacherComments.vue'
import TeacherEvaluations from '@/views/teacher/TeacherEvaluations.vue'
import TeacherGradeHistory from '@/views/teacher/TeacherGradeHistory.vue'
import StudentDashboard from '@/views/student/StudentDashboard.vue'
import TimetableView from '@/views/TimetableView.vue'
import EvaluationsView from '@/views/EvaluationsView.vue'
import { useAuthStore, type Role } from '@/stores/auth'

declare module 'vue-router' {
  interface RouteMeta {
    title?: string
    roles?: Role[]
    endpoint?: string
    columns?: Array<[string, string]>
    description?: string
  }
}

const routes: RouteRecordRaw[] = [
  { path: '/login', component: LoginView, meta: { title: '登录' } },
  { path: '/change-password', component: PasswordChangeView, meta: { title: '修改初始密码' } },
  {
    path: '/',
    component: AppLayout,
    children: [
      { path: '', redirect: '/login' },
      { path: 'admin/dashboard', component: AdminDashboard, meta: { title: '教学工作台', roles: ['SYSTEM_ADMIN'] } },
      { path: 'admin/users', component: UsersView, meta: { title: '用户管理', roles: ['SYSTEM_ADMIN'] } },
      { path: 'admin/courses', component: ResourceView, meta: { title: '课程管理', description: '维护课程编号、学分与开课单位', roles: ['SYSTEM_ADMIN'], endpoint: '/admin/courses', columns: [['course_code','课程编号'],['name','课程名称'],['credit','学分'],['total_hours','学时'],['department','开课单位'],['status','状态']] } },
      { path: 'admin/teaching-classes', component: ResourceView, meta: { title: '教学班', description: '维护开课关系、教师与学期', roles: ['SYSTEM_ADMIN'], endpoint: '/admin/teaching-classes', columns: [['class_code','教学班'],['course_name','课程'],['teacher_name','任课教师'],['academic_year','学年'],['semester','学期'],['status','状态']] } },
      { path: 'admin/timetable', component: TimetableView, meta: { title: '课表管理', roles: ['SYSTEM_ADMIN'], endpoint: '/admin/timetable' } },
      { path: 'admin/grades', component: ResourceView, meta: { title: '成绩管理', description: '查询全校成绩与发布状态', roles: ['SYSTEM_ADMIN'], endpoint: '/admin/grades', columns: [['student_no','学号'],['student_name','姓名'],['course_name','课程'],['usual_score','平时'],['exam_score','考试'],['final_score','总评'],['status','状态']] } },
      { path: 'admin/evaluations', component: ResourceView, meta: { title: '教学评价', description: '查看匿名教学评价统计', roles: ['SYSTEM_ADMIN'], endpoint: '/admin/evaluations/summary', columns: [['submitted','已提交'],['average_rating','平均评分']] } },
      { path: 'admin/import-jobs', component: ImportView, meta: { title: '导入任务', roles: ['SYSTEM_ADMIN'] } },
      { path: 'admin/audit-logs', component: ResourceView, meta: { title: '审计日志', description: '追踪重要操作与拒绝访问', roles: ['SYSTEM_ADMIN'], endpoint: '/admin/audit-logs', columns: [['occurred_at','时间'],['actor_role','角色'],['action','操作'],['target_type','对象'],['result','结果'],['status_code','状态码']] } },
      { path: 'teacher/dashboard', component: TeacherDashboard, meta: { title: '教师工作台', roles: ['TEACHER'] } },
      { path: 'teacher/classes', component: TeacherClasses, meta: { title: '我的教学班', roles: ['TEACHER'] } },
      { path: 'teacher/classes/:id/grades', component: TeacherGrades, meta: { title: '成绩管理', roles: ['TEACHER'] } },
      { path: 'teacher/student-comments', component: TeacherComments, meta: { title: '学生评语', roles: ['TEACHER'] } },
      { path: 'teacher/evaluations', component: TeacherEvaluations, meta: { title: '教学评价', roles: ['TEACHER'] } },
      { path: 'teacher/grade-history', component: TeacherGradeHistory, meta: { title: '成绩历史', roles: ['TEACHER'] } },
      { path: 'student/dashboard', component: StudentDashboard, meta: { title: '学生工作台', roles: ['STUDENT'] } },
      { path: 'student/timetable', component: TimetableView, meta: { title: '我的课表', roles: ['STUDENT'], endpoint: '/student/me/timetable' } },
      { path: 'student/grades', component: ResourceView, meta: { title: '我的成绩', roles: ['STUDENT'], endpoint: '/student/me/grades', columns: [['course_code','课程编号'],['course_name','课程名称'],['usual_score','平时成绩'],['exam_score','考试成绩'],['final_score','总评成绩'],['status','状态']] } },
      { path: 'student/comments', component: ResourceView, meta: { title: '教师评语', roles: ['STUDENT'], endpoint: '/student/me/comments', columns: [['course_name','课程'],['learning_attitude','学习态度'],['class_performance','课堂表现'],['homework_completion','作业完成'],['comment','教师评语']] } },
      { path: 'student/evaluations', component: EvaluationsView, meta: { title: '教学评价', roles: ['STUDENT'] } },
    ],
  },
  { path: '/403', component: () => import('@/views/StatusView.vue'), props: { code: '403', message: '没有权限访问此页面' } },
  { path: '/:pathMatch(.*)*', component: () => import('@/views/StatusView.vue'), props: { code: '404', message: '页面不存在' } },
]

const router = createRouter({ history: createWebHistory(), routes })

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  if (!auth.ready) await auth.restore()
  if (to.path === '/login') {
    if (!auth.user) return true
    return auth.user.must_change_password ? '/change-password' : auth.home
  }
  if (!auth.user) return { path: '/login', query: { redirect: to.fullPath } }
  if (to.path === '/change-password') {
    return auth.user.must_change_password ? true : auth.home
  }
  if (auth.user.must_change_password) return '/change-password'
  if (to.meta.roles && !to.meta.roles.includes(auth.user.role)) return '/403'
  return true
})

export default router
