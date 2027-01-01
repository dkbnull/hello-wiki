import DefaultTheme from 'vitepress/theme'
import { defineComponent, h, onMounted, watch } from 'vue'
import { useData } from 'vitepress'
import ProgressBar from './ProgressBar.vue'
import OutlineAutoScroll from './OutlineAutoScroll.vue'
import CreatedTime from './components/CreatedTime.vue'
import './custom.css'

// 主题偏好与 Hello Blog 共享 hello-null-theme 键：进入站点时应用已保存偏好，切换时回写
const ThemeSync = defineComponent({
  name: 'ThemeSync',
  setup() {
    const { isDark } = useData()
    onMounted(() => {
      const saved = localStorage.getItem('hello-null-theme')
      if ((saved === 'dark' || saved === 'light') && (saved === 'dark') !== isDark.value) {
        isDark.value = saved === 'dark'
      }
      watch(isDark, v => {
        localStorage.setItem('hello-null-theme', v ? 'dark' : 'light')
      })
    })
    return () => null
  },
})

export default {
  extends: DefaultTheme,
  Layout: defineComponent({
    name: 'WikiLayout',
    setup() {
      return () =>
        h(DefaultTheme.Layout, null, {
          'layout-top': () => [h(ProgressBar), h(OutlineAutoScroll), h(ThemeSync)],
          // 页脚：创建时间显示在“最后更新”之前
          'doc-footer-before': () => h(CreatedTime),
        })
    },
  }),
}
