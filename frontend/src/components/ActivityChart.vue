<script setup lang="ts">
import { BarChart, LineChart } from 'echarts/charts'
import { GridComponent, LegendComponent, TooltipComponent } from 'echarts/components'
import { init, use, type ECharts } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { onBeforeUnmount, onMounted, ref } from 'vue'

use([BarChart, LineChart, GridComponent, LegendComponent, TooltipComponent, CanvasRenderer])
const host = ref<HTMLDivElement>()
let chart: ECharts | undefined
const resize = () => chart?.resize()
onMounted(() => {
  if (!host.value) return
  chart = init(host.value)
  chart.setOption({
    color: ['#0b8b88', '#bfe4e3'],
    tooltip: { trigger: 'axis' },
    legend: { top: 2, left: 0, textStyle: { color: '#526079' }, data: ['教学班', '课程节次'] },
    grid: { left: 38, right: 24, top: 48, bottom: 28 },
    xAxis: { type: 'category', data: ['周一', '周二', '周三', '周四', '周五', '周六', '周日'], axisLine: { lineStyle: { color: '#dfe5eb' } }, axisTick: { show: false } },
    yAxis: { type: 'value', splitLine: { lineStyle: { color: '#edf1f4', type: 'dashed' } } },
    series: [
      { name: '课程节次', type: 'bar', barWidth: 36, data: [128, 162, 176, 154, 122, 64, 28], itemStyle: { color: '#cfe9e8' } },
      { name: '教学班', type: 'line', smooth: .2, symbolSize: 7, data: [38, 46, 52, 45, 36, 19, 9], lineStyle: { width: 2 }, itemStyle: { borderWidth: 2, color: '#fff' } },
    ],
  })
  window.addEventListener('resize', resize)
})
onBeforeUnmount(() => { window.removeEventListener('resize', resize); chart?.dispose() })
</script>

<template><div ref="host" class="chart" /></template>
<style scoped>.chart { width: 100%; height: 310px; }</style>
