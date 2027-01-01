// 构建期动态生成顶部导航与分区侧栏（仅 config.mts 使用，含 Node 依赖）
import { readdirSync } from 'node:fs'
import { join } from 'node:path'
import { CATEGORY_NAMES, GROUPS, articleTitle } from './categories'

// 读取分类目录下的文章文件（不含 README），按文件名排序生成 sidebar 条目
function categoryItems(dir: string): { text: string; link: string }[] {
  const files = readdirSync(join(process.cwd(), dir))
    .filter(f => f.toLowerCase().endsWith('.md') && f !== 'README.md')
    .sort()
  return [
    { text: '总览', link: `/${dir}/README` },
    ...files.map(f => ({ text: articleTitle(f), link: `/${dir}/${f.replace(/\.md$/, '')}` })),
  ]
}

// 顶部导航：一级分组下拉，列出组内分类
// 分区侧栏：左侧仅显示当前分组下的分类及其文章（两级导航，当前分类自动展开）
export function buildNavSidebar() {
  const nav = GROUPS.map(group => ({
    text: group.text,
    items: group.dirs.map(dir => ({ text: CATEGORY_NAMES[dir], link: `/${dir}/README` })),
  }))

  const sidebar: Record<string, { text: string; collapsed: boolean; items: { text: string; link: string }[] }[]> = {}
  for (const group of GROUPS) {
    for (const dir of group.dirs) {
      sidebar[`/${dir}/`] = group.dirs.map(d => ({
        text: CATEGORY_NAMES[d],
        collapsed: d !== dir,
        items: categoryItems(d),
      }))
    }
  }
  // 非分类路径（如 DIRECTORY 页）不显示侧栏
  sidebar['/'] = []
  return { nav, sidebar }
}
