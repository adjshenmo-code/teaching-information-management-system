<script setup lang="ts">
defineProps<{ code: string; message: string }>()
</script>
<template><main class="status-page"><strong>{{ code }}</strong><h1>{{ message }}</h1><RouterLink to="/">返回系统首页</RouterLink></main></template>
<style scoped>.status-page { display: grid; min-height: 100vh; place-content: center; text-align: center; }.status-page strong { color: var(--teal-600); font-size: 96px; line-height: 1; }.status-page h1 { margin: 20px 0; }.status-page a { color: var(--teal-700); }</style>
