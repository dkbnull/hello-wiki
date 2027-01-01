import { defineConfig } from 'vitepress'
import { withMermaid } from 'vitepress-plugin-mermaid'
import { execSync } from 'node:child_process'
import { buildNavSidebar } from './sidebar'

// 顶部导航 = 一级分组下拉 + 末尾的仓库下拉
const { nav: groupNav, sidebar } = buildNavSidebar()
const nav = [
  ...groupNav,
  { text: '仓库', items: [
    { text: 'GitHub', link: 'https://github.com/dkbnull/hello-wiki' },
    { text: 'Gitee', link: 'https://gitee.com/dkbnull/hello-wiki' },
  ] },
]

export default withMermaid(
  defineConfig({
    lang: 'zh-CN',
    title: 'Hello Wiki',
    description:
      '个人技术知识库：Java、Python、Spring Boot、Spring Cloud、Vue、Android、数据库、Redis、Linux、Docker 等技术领域的实践文章与学习笔记',

    // GitHub Pages 项目站点部署在 dkbnull.github.io/hello-wiki/ 子路径下
    base: '/hello-wiki/',
    srcDir: '.',
    // README.md 仅用于 GitHub/Gitee 仓库首页，不进入站点
    srcExclude: ['README.md'],

    // 文章示例代码中的 localhost 演示地址会被误报为死链接
    ignoreDeadLinks: [/^https?:\/\/localhost/],

    // 注入文章创建时间（git 首次提交日期，供页脚 CreatedTime 组件显示）
    transformPageData(page) {
      try {
        const log = execSync(
          `git log --diff-filter=A --follow --format=%at -- "${page.relativePath}"`,
          { encoding: 'utf8' },
        )
        const times = log.split('\n').filter(Boolean)
        if (times.length > 0) {
          page.frontmatter.createdAt = Number(times[times.length - 1]) * 1000
        }
      } catch {
        // 无 git 历史时跳过
      }
    },

    // 正文含 badges 等原生 HTML，需开启 HTML 渲染
    markdown: { html: true },

    lastUpdated: true,
    head: [['link', { rel: 'icon', type: 'image/svg+xml', href: '/hello-wiki/favicon.svg' }]],

    themeConfig: {
      siteTitle: 'Hello Wiki',
      logo: '/hello-wiki/favicon.svg',

      nav,
      sidebar,

      outline: { level: [2, 3], label: '本页目录' },
      docFooter: { prev: '上一篇', next: '下一篇' },
      returnToTopLabel: '回到顶部',
      sidebarMenuLabel: '目录',
      lastUpdated: { text: '最后更新' },

      search: {
        provider: 'local',
        options: {
          translations: {
            button: { buttonText: '搜索文章', buttonAriaLabel: '搜索' },
            modal: {
              noResultsText: '没有找到相关文章',
              resetButtonTitle: '清空关键字',
              footer: { selectText: '选择', navigateText: '切换', closeText: '关闭' },
            },
          },
          miniSearch: {
            options: {
              // 中文按单字切分，英文按单词切分
              tokenize: (text: string) =>
                text.toLowerCase().match(/[a-z0-9]+|[\u4e00-\u9fff]/g) ?? [],
            },
            searchOptions: { fuzzy: 0.2, prefix: true },
          },
        },
      },

      socialLinks: [{ icon: 'github', link: 'https://github.com/dkbnull/hello-wiki' }],

      footer: {
        message: '基于 MIT 协议开源',
        copyright: '© 2026 dkbnull. Hello Wiki',
      },
    },
  }),
)
