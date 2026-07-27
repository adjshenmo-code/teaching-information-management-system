<template>
  <span class="brand-mark" aria-hidden="true">
    <svg viewBox="0 0 32 32" role="img">
      <path d="M4 5.5c4.9.1 8.3 1.4 10.5 3.6v17.4C12 24.8 8.5 23.8 4 24V5.5Z" />
      <path d="M28 5.5c-4.9.1-8.3 1.4-10.5 3.6v17.4c2.5-1.7 6-2.7 10.5-2.5V5.5Z" />
      <path d="M15.9 8.8v17.9" class="spine" />
    </svg>
  </span>
</template>

<style scoped>
.brand-mark { display: inline-grid; width: 34px; height: 34px; place-items: center; color: var(--teal-600); }
svg { width: 31px; fill: currentColor; }
.spine { fill: none; stroke: white; stroke-width: 1.2; }
</style>

