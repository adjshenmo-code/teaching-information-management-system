<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '@/api/client'
const route = useRoute()
const rows = ref<any[]>([])
const weekdays = ['周一','周二','周三','周四','周五','周六','周日']
const periods = [1,3,5,7]
onMounted(async () => { rows.value = (await api.get(route.meta.endpoint as string)).data.data })
function slot(day: number, start: number) { return rows.value.find(row => row.weekday === day && row.start_period >= start && row.start_period < start + 2) }
const total = computed(() => rows.value.length)
</script>
<template>
  <div class="page">
    <div class="page-heading"><div><h1>{{ route.meta.title }}</h1><p>第 1–16 教学周，共 {{ total }} 个课表条目。</p></div></div>
    <section class="surface timetable-scroll">
      <div class="timetable">
        <div class="timetable-head"><span>节次</span><strong v-for="day in weekdays" :key="day">{{ day }}</strong></div>
        <div v-for="period in periods" :key="period" class="timetable-row">
          <div class="period"><strong>{{ period }}–{{ period+1 }}</strong><span>{{ 8 + period }}:00</span></div>
          <div v-for="day in 7" :key="day" class="slot">
            <article v-if="slot(day, period)">
              <strong>{{ slot(day, period).course_name }}</strong>
              <span>{{ slot(day, period).location }}</span>
              <small>{{ slot(day, period).week_start }}–{{ slot(day, period).week_end }} 周 · {{ slot(day, period).class_code }}</small>
            </article>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>
<style scoped>
.timetable-scroll{max-width:100%;overflow-x:auto}.timetable{min-width:920px}.timetable-head,.timetable-row{display:grid;grid-template-columns:80px repeat(7,minmax(120px,1fr))}.timetable-head{min-height:48px;align-items:center;background:var(--surface);border-bottom:1px solid var(--line)}.timetable-head>*{padding:0 12px;text-align:center;color:var(--ink-600)}.timetable-row{min-height:128px;border-bottom:1px solid var(--line-soft)}.timetable-row:last-child{border:0}.period{display:flex;flex-direction:column;align-items:center;justify-content:center;border-right:1px solid var(--line-soft)}.period span{margin-top:6px;color:var(--ink-400);font-size:12px}.slot{padding:7px;border-right:1px solid var(--line-soft)}.slot article{height:100%;padding:12px;border-left:3px solid var(--teal-600);border-radius:5px;background:var(--teal-050)}.slot strong,.slot span,.slot small{display:block}.slot span{margin-top:8px;color:var(--ink-600)}.slot small{margin-top:8px;color:var(--ink-400);line-height:1.5}
</style>
