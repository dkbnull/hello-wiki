<script setup>
import { onUnmounted, ref } from 'vue'
import { useRouter } from 'vitepress'

const loading = ref(false)
const progress = ref(0)
let timer = null
let doneTimer = null

function start() {
  clearTimeout(doneTimer)
  loading.value = true
  progress.value = 25
  // 缓慢爬升到 80%，避免长时间停留在初始值
  timer = setInterval(() => {
    if (progress.value < 80) progress.value += 10
  }, 150)
}

function done() {
  clearInterval(timer)
  progress.value = 100
  doneTimer = setTimeout(() => {
    loading.value = false
    progress.value = 0
  }, 200)
}

const router = useRouter()
router.onBeforeRouteChange = start
router.onAfterRouteChanged = done

onUnmounted(() => {
  clearInterval(timer)
  clearTimeout(doneTimer)
})
</script>

<template>
  <div v-show="loading" class="route-progress" :style="{ width: progress + '%' }"></div>
</template>

<style scoped>
.route-progress {
  position: fixed;
  top: 0;
  left: 0;
  height: 2px;
  background: var(--vp-c-brand-1);
  z-index: 1000;
  transition: width 0.15s ease-out;
}
</style>
