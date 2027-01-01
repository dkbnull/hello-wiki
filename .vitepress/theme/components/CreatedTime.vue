<script setup>
import { computed } from 'vue'
import { useData } from 'vitepress'

const { page } = useData()
const createdAt = computed(() => page.value.frontmatter.createdAt)

// 与“最后更新”一致的日期时间格式：2023/3/8 22:09
function format(ts) {
  const d = new Date(ts)
  const hh = String(d.getHours()).padStart(2, '0')
  const mm = String(d.getMinutes()).padStart(2, '0')
  return `${d.getFullYear()}/${d.getMonth() + 1}/${d.getDate()} ${hh}:${mm}`
}
</script>

<template>
  <p v-if="createdAt" class="wiki-created-time">创建时间: {{ format(createdAt) }}</p>
</template>

<style scoped>
/* 对齐 VPLastUpdated 样式：14px/500/32px 行高/次要文字色 */
.wiki-created-time {
  line-height: 32px;
  font-size: 14px;
  font-weight: 500;
  color: var(--vp-c-text-2);
}
</style>
