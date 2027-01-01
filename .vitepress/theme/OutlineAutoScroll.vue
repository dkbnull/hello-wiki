<script setup>
import { onContentUpdated } from 'vitepress'
import { onMounted, onUnmounted } from 'vue'

// 计算激活项相对滚动容器的纵向位置，越界时滚动到容器中部
function adjust() {
  const container = document.querySelector('.VPDoc .aside-container')
  if (!container) return
  const link = container.querySelector('.VPDocAsideOutline a.active')
  if (!link) return
  const linkTop =
    link.getBoundingClientRect().top - container.getBoundingClientRect().top + container.scrollTop
  if (linkTop < container.scrollTop || linkTop > container.scrollTop + container.clientHeight - link.offsetHeight - 40) {
    container.scrollTo({
      top: Math.max(0, linkTop - container.clientHeight / 2),
      behavior: 'smooth',
    })
  }
}

let raf = 0
function onScroll() {
  cancelAnimationFrame(raf)
  raf = requestAnimationFrame(adjust)
}

onContentUpdated(() => {
  // 切换页面后大纲重建，回到顶部再定位当前激活项
  const container = document.querySelector('.VPDoc .aside-container')
  if (container) container.scrollTop = 0
  requestAnimationFrame(adjust)
})

onMounted(() => {
  window.addEventListener('scroll', onScroll, { passive: true })
})

onUnmounted(() => {
  window.removeEventListener('scroll', onScroll)
  cancelAnimationFrame(raf)
})
</script>

<template>
  <!-- 无渲染节点，仅挂载右侧大纲滚动跟随逻辑 -->
  <div style="display: none"></div>
</template>
