#!/usr/bin/env python
# -*- coding: utf-8 -*-
r"""
GitHub Pages 构建脚本：将仓库 Markdown 构建为静态站点，输出到 _site 目录。

- 首页 index.html 按分类卡片网格生成（终端科技风 + 玻璃拟态 + 双主题）
- 各目录 README.md 转换为索引页：左侧分类导航 Sidebar + 文章正文
- 文章页沿用 md2html.py 的 Typora 风格模板
- 文章内相对 .md 链接重写为对应 .html
- 复制图片、图标等资源，生成 .nojekyll

依赖：
- Markdown、Pygments（见 requirements.txt）

用法：
    python build_pages.py
"""

import os
import re
import shutil
import string
import sys

import md2html

ROOT = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(ROOT, "_site")

# 构建时跳过的目录（隐藏目录、虚拟环境、构建输出等）
EXCLUDE_DIRS = {".git", ".github", ".idea", ".venv", "__pycache__", "_site", ".screenshots"}
# 不复制进站点的文件（构建脚本与依赖清单）
EXCLUDE_FILES = {"md2html.py", "build_pages.py", "requirements.txt", ".gitignore"}

REPO_URL = "https://github.com/dkbnull/hello-wiki"
BLOG_URL = "https://blog.wbnull.cn/"

# 分类数据：(目录, 显示名, 描述, 图标)
CATEGORIES = [
    ("01-Java", "Java", "Java 语言基础与进阶实践", "java.svg"),
    ("02-Python", "Python", "Python 语言学习与实践", ""),
    ("03-Dart", "Dart", "Dart 语言学习与实践", ""),
    ("10-SpringBoot", "Spring Boot", "Spring Boot 框架从入门到进阶系列教程", "springboot.svg"),
    ("11-SpringCloud", "Spring Cloud", "Spring Cloud 微服务架构系列教程", "springcloud.svg"),
    ("20-HTML-CSS-JS", "HTML / CSS / JS", "HTML、CSS、JavaScript 前端基础", ""),
    ("21-Vue", "Vue", "Vue.js 框架学习与原理剖析", "vue.svg"),
    ("30-Android", "Android", "Android 应用开发实践", "android.svg"),
    ("40-Database", "Database", "MySQL、PostgreSQL、SQL Server 实践", "database.svg"),
    ("41-Redis", "Redis", "Redis 内存数据库学习笔记", "redis.svg"),
    ("50-Linux", "Linux", "Linux 系统运维实践", "linux.svg"),
    ("51-Docker", "Docker", "Docker 容器技术实践", "docker.svg"),
    ("52-Nginx", "Nginx", "Nginx 服务器配置与实践", ""),
    ("53-Kubernetes", "Kubernetes", "Kubernetes 容器编排实践", ""),
    ("60-DataStructures", "DataStructures", "数据结构基础理论与实现", ""),
    ("61-Algorithms", "Algorithms", "算法学习与实战", ""),
    ("62-OperatingSystem", "OperatingSystem", "操作系统基础知识", ""),
    ("63-ComputerNetworks", "ComputerNetworks", "计算机网络基础知识", ""),
    ("99-Misc", "Misc", "未归类的技术实践与工具使用", "misc.svg"),
]
CATEGORY_MAP = {c[0]: c for c in CATEGORIES}

# 分组（首页展示顺序）
GROUPS = [
    ("编程语言", ["01-Java", "02-Python", "03-Dart"]),
    ("后端开发", ["10-SpringBoot", "11-SpringCloud"]),
    ("前端开发", ["20-HTML-CSS-JS", "21-Vue"]),
    ("移动端开发", ["30-Android"]),
    ("数据技术", ["40-Database", "41-Redis"]),
    ("基础设施与运维", ["50-Linux", "51-Docker", "52-Nginx", "53-Kubernetes"]),
    ("计算机科学基础", ["60-DataStructures", "61-Algorithms", "62-OperatingSystem", "63-ComputerNetworks"]),
    ("开发工具与杂项", ["99-Misc"]),
]


# --------------------------------------------------------------------------- #
# 站点样式：终端科技风 + 玻璃拟态 + 双主题（对齐 Hello Blog 设计规范）
# --------------------------------------------------------------------------- #
SITE_CSS = string.Template(r"""
@import url('https://fonts.loli.net/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;700&display=swap');

:root {
  --primary-color: #42b883;
  --primary-hover: #5ce0a0;
  --primary-light: rgba(66, 184, 131, 0.08);
  --accent-purple: #8b5cf6;
  --gradient-neon: linear-gradient(135deg, #42b883 0%, #8b5cf6 100%);

  --text-color: #0f172a;
  --text-secondary: #475569;
  --text-tertiary: #94a3b8;

  --background-color: #f8fafc;
  --background-secondary: #ffffff;
  --background-code: #f1f5f9;

  --glow-cyan: rgba(66, 184, 131, 0.3);
  --glow-orb-opacity: 0.1;

  --color-success: #10b981;

  --glass-bg: rgba(255, 255, 255, 0.7);
  --glass-border: rgba(15, 23, 42, 0.08);
  --grid-color: rgba(15, 23, 42, 0.05);

  --shadow-lg: 0 10px 25px -5px rgba(15, 23, 42, 0.1);
  --shadow-glow: 0 0 16px var(--glow-cyan);

  --radius-sm: 6px;
  --radius-md: 8px;
  --radius-xl: 16px;
  --radius-pill: 999px;

  --spacing-xs: 4px;
  --spacing-sm: 8px;
  --spacing-md: 16px;
  --spacing-lg: 24px;
  --spacing-xl: 48px;
  --spacing-2xl: 64px;

  --font-size-xs: 0.75rem;
  --font-size-sm: 0.875rem;
  --font-size-lg: 1.125rem;
  --font-size-xl: 1.25rem;
  --font-size-2xl: 1.5rem;
  --font-size-4xl: 3rem;

  --font-sans: "Inter", system-ui, -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  --font-mono: "JetBrains Mono", "Fira Code", "SF Mono", "Cascadia Code", Consolas, "Courier New", monospace;

  --header-height: 64px;
  --sidebar-width: 260px;
  --container-max: 1200px;

  --transition: all 0.2s ease;
  --transition-normal: all 0.3s ease;
}

:root[data-theme="dark"] {
  --primary-color: #2c8a65;
  --primary-hover: #247a59;
  --primary-light: rgba(66, 184, 131, 0.15);
  --accent-purple: #7c3aed;
  --gradient-neon: linear-gradient(135deg, #2c8a65 0%, #7c3aed 100%);

  --text-color: #e2e8f0;
  --text-secondary: #94a3b8;
  --text-tertiary: #64748b;

  --background-color: #0a0e1a;
  --background-secondary: #111827;
  --background-code: rgba(30, 41, 59, 0.6);

  --glow-cyan: rgba(66, 184, 131, 0.45);
  --glow-orb-opacity: 0.18;

  --glass-bg: rgba(17, 24, 39, 0.55);
  --glass-border: rgba(148, 163, 184, 0.14);
  --grid-color: rgba(66, 184, 131, 0.04);

  --shadow-lg: 0 10px 25px -5px rgba(0, 0, 0, 0.6);
  --shadow-glow: 0 0 20px var(--glow-cyan);
}

* { box-sizing: border-box; margin: 0; padding: 0; }
html { scroll-behavior: smooth; }

body {
  font-family: var(--font-sans);
  line-height: 1.6;
  color: var(--text-color);
  background-color: var(--background-color);
  background-image: linear-gradient(var(--grid-color) 1px, transparent 1px),
    linear-gradient(90deg, var(--grid-color) 1px, transparent 1px);
  background-size: 48px 48px;
  background-attachment: fixed;
  transition: background-color 0.3s ease, color 0.3s ease;
  min-height: 100vh;
}

a { color: var(--primary-color); text-decoration: none; transition: var(--transition); }
a:hover { color: var(--primary-hover); text-shadow: 0 0 8px var(--glow-cyan); }

.container { max-width: var(--container-max); margin: 0 auto; padding: 0 var(--spacing-md); }

/* ===== 辉光球 ===== */
.glow-orb {
  position: fixed;
  border-radius: 50%;
  filter: blur(90px);
  opacity: var(--glow-orb-opacity);
  pointer-events: none;
  z-index: 0;
}
.glow-orb.cyan { width: 420px; height: 420px; top: -120px; left: -120px; background: var(--primary-color); }
.glow-orb.purple { width: 380px; height: 380px; bottom: -100px; right: -100px; background: var(--accent-purple); }

.layout { display: flex; flex-direction: column; min-height: 100vh; position: relative; }
.main { flex: 1; position: relative; z-index: 1; }

/* ===== Header ===== */
.header {
  position: sticky;
  top: 0;
  z-index: 100;
  height: var(--header-height);
  background: var(--background-color);
  border-bottom: 1px solid var(--glass-border);
}
.header-inner { display: flex; justify-content: space-between; align-items: center; height: 100%; }
.brand { display: flex; align-items: center; gap: var(--spacing-sm); color: var(--text-color); }
.brand:hover { color: var(--text-color); text-shadow: none; }
.logo { width: 32px; height: 32px; }
.brand-text { font-size: var(--font-size-xl); font-weight: 700; color: var(--text-color); letter-spacing: -0.01em; }
.header-right { display: flex; align-items: center; gap: var(--spacing-lg); }
.nav { display: flex; gap: var(--spacing-lg); align-items: center; }
.nav-link { position: relative; font-size: var(--font-size-sm); font-weight: 500; color: var(--text-color); opacity: 0.65; }
.nav-link:hover, .nav-link.active { color: var(--primary-color); opacity: 1; }
.nav-link.active { font-weight: 600; background: var(--primary-light); border-radius: var(--radius-md); padding: var(--spacing-xs) var(--spacing-sm); }

.theme-toggle {
  width: 36px;
  height: 36px;
  background: var(--glass-bg);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  border: 1px solid var(--glass-border);
  color: var(--text-color);
  cursor: pointer;
  border-radius: var(--radius-md);
  transition: var(--transition);
  display: flex;
  align-items: center;
  justify-content: center;
}
.theme-toggle:hover { border-color: var(--primary-color); color: var(--primary-color); box-shadow: var(--shadow-glow); }
.theme-toggle svg { width: 20px; height: 20px; }
[data-theme="dark"] .theme-toggle .icon-sun { display: none; }
:root:not([data-theme="dark"]) .theme-toggle .icon-moon { display: none; }

/* ===== 卡片 ===== */
.card {
  position: relative;
  padding: var(--spacing-lg);
  border-radius: var(--radius-xl);
  background: var(--glass-bg);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border: 1px solid var(--glass-border);
  transition: var(--transition-normal);
  overflow: hidden;
}
.card::after {
  content: '';
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: 0;
  background: var(--gradient-neon);
  transform: scaleY(0);
  transform-origin: top;
  transition: transform 0.3s ease;
}
.card:hover { transform: translateY(-4px); border-color: var(--primary-color); box-shadow: var(--shadow-glow), var(--shadow-lg); }
.card:hover::after { transform: scaleY(1); }

/* ===== 首页 ===== */
.home { padding: var(--spacing-md) 0 var(--spacing-xl); }
.hero { padding: var(--spacing-xl) 0 var(--spacing-lg); text-align: center; }
.hero-title { font-size: var(--font-size-4xl); font-weight: 800; letter-spacing: -0.02em; color: var(--text-color); line-height: 1.2; }
.hero-sub { margin-top: var(--spacing-md); font-family: var(--font-mono); font-size: var(--font-size-lg); color: var(--text-secondary); }
.hero-desc { margin-top: var(--spacing-sm); color: var(--text-secondary); max-width: 640px; margin-left: auto; margin-right: auto; }

.category-group { margin-top: var(--spacing-lg); }
.group-title {
  font-size: var(--font-size-2xl);
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--text-color);
  padding-bottom: var(--spacing-sm);
  border-bottom: 1px solid var(--glass-border);
}
.group-title::before { content: '## '; color: var(--primary-color); opacity: 0.7; font-family: var(--font-mono); }

.category-grid {
  margin-top: var(--spacing-lg);
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: var(--spacing-md);
}
.category-card { display: flex; align-items: center; gap: var(--spacing-md); color: var(--text-color); }
.category-card:hover { text-decoration: none; }
.category-card:hover .card-name { color: var(--primary-color); }
.card-icon { width: 32px; height: 32px; object-fit: contain; flex-shrink: 0; }
.icon-letter {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  font-family: var(--font-mono);
  font-weight: 700;
  color: var(--primary-color);
  background: var(--primary-light);
  border: 1px solid var(--glass-border);
  border-radius: var(--radius-sm);
}
.sidebar-link .icon-letter { width: 20px; height: 20px; font-size: 12px; }
.category-card .icon-letter { width: 32px; height: 32px; font-size: 16px; border-radius: var(--radius-md); }
.card-text { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.card-name { font-size: var(--font-size-base); font-weight: 600; transition: var(--transition); }
.card-desc {
  font-size: var(--font-size-sm);
  color: var(--text-secondary);
  line-height: 1.5;
}
.card-count {
  margin-left: auto;
  flex-shrink: 0;
  font-size: var(--font-size-xs);
  font-family: var(--font-mono);
  color: var(--primary-color);
  padding: 2px 10px;
  border-radius: var(--radius-pill);
  background: var(--primary-light);
}

/* ===== 页面布局（Sidebar + 正文） ===== */
.page-layout { display: flex; gap: var(--spacing-xl); padding: var(--spacing-md) 0 var(--spacing-xl); }
.page-content { flex: 1; min-width: 0; }

.sidebar {
  width: var(--sidebar-width);
  background: var(--glass-bg);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border-radius: var(--radius-xl);
  padding: var(--spacing-lg);
  border: 1px solid var(--glass-border);
  position: sticky;
  top: calc(var(--header-height) + var(--spacing-md));
  align-self: flex-start;
  max-height: calc(100vh - var(--header-height) - var(--spacing-md) * 2);
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
}
.sidebar-title {
  display: flex;
  align-items: center;
  gap: var(--spacing-sm);
  font-size: var(--font-size-lg);
  font-weight: 700;
  color: var(--text-color);
  margin: 0 0 var(--spacing-lg);
  padding-bottom: var(--spacing-sm);
  border-bottom: 1px solid var(--glass-border);
  letter-spacing: -0.01em;
  flex-shrink: 0;
}
.title-marker {
  display: inline-block;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--color-success);
  box-shadow: 0 0 8px var(--color-success);
  animation: pulse 2s ease infinite;
}
@keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.4; } }
.sidebar-menu { list-style: none; padding: 0; margin: 0; overflow-y: auto; flex: 1; min-height: 0; }
.sidebar-menu li { margin-bottom: var(--spacing-xs); }
.sidebar-link {
  position: relative;
  color: var(--text-color);
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px var(--spacing-sm);
  border-radius: var(--radius-md);
  font-size: var(--font-size-sm);
  font-family: var(--font-mono);
  border: 1px solid transparent;
  overflow: hidden;
  opacity: 0.85;
}
.sidebar-link::before {
  content: '';
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: 2px;
  background: var(--gradient-neon);
  transform: scaleY(0);
  transform-origin: top;
  transition: transform 0.3s ease;
}
.sidebar-link:hover { background: var(--primary-light); color: var(--primary-color); border-color: var(--glass-border); text-decoration: none; opacity: 1; }
.sidebar-link:hover::before, .sidebar-link.active::before { transform: scaleY(1); }
.sidebar-link.active { background: var(--primary-light); color: var(--primary-color); border-color: var(--glass-border); font-weight: 600; opacity: 1; }
.sidebar-link .icon { width: 20px; height: 20px; object-fit: contain; flex-shrink: 0; border-radius: var(--radius-sm); }
.count {
  margin-left: auto;
  font-size: var(--font-size-xs);
  font-family: var(--font-mono);
  color: var(--text-tertiary);
  padding: 2px 8px;
  border-radius: var(--radius-pill);
  background: var(--primary-light);
  border: 1px solid transparent;
}
.sidebar-link.active .count { color: var(--primary-color); border-color: var(--glass-border); }

/* ===== 索引页正文 ===== */
.article-card {
  position: relative;
  width: 800px;
  max-width: 100%;
  margin: 0 auto;
  padding: var(--spacing-lg) var(--spacing-xl);
  border-radius: var(--radius-xl);
  background: var(--glass-bg);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border: 1px solid var(--glass-border);
  overflow: hidden;
}
.article-card::after {
  content: '';
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: 0;
  background: var(--gradient-neon);
  transform: scaleY(0);
  transform-origin: top;
  transition: transform 0.3s ease;
}
.article-card:hover::after { transform: scaleY(1); }

.article-body { line-height: 1.8; color: var(--text-color); }
.article-body h1, .article-body h2, .article-body h3,
.article-body h4, .article-body h5, .article-body h6 {
  margin-top: var(--spacing-xl);
  font-weight: 700;
  line-height: 1.4;
  letter-spacing: -0.01em;
}
.article-body h1 { font-size: 2rem; padding-bottom: 0.3em; border-bottom: 1px solid var(--glass-border); margin-top: var(--spacing-sm); }
.article-body h2 { font-size: 1.5rem; padding-bottom: 0.3em; border-bottom: 1px solid var(--glass-border); }
.article-body h2::before { content: '## '; color: var(--primary-color); opacity: 0.7; font-family: var(--font-mono); }
.article-body h3 { font-size: 1.25rem; }
.article-body h3::before { content: '### '; color: var(--accent-purple); opacity: 0.7; font-family: var(--font-mono); }
.article-body p { margin-bottom: var(--spacing-md); }
.article-body code {
  background: var(--background-code);
  color: var(--primary-color);
  padding: 2px 6px;
  border-radius: var(--radius-sm);
  font-family: var(--font-mono);
  font-size: 0.9em;
}
.article-body pre, .article-body .codehilite {
  background: var(--background-code);
  border: 1px solid var(--glass-border);
  border-radius: var(--radius-md);
  padding: var(--spacing-md);
  margin: var(--spacing-md) 0;
  overflow-x: auto;
}
.article-body .codehilite pre { background: transparent; border: 0; padding: 0; margin: 0; }
.article-body .codehilite pre code { background: transparent; color: inherit; padding: 0; border: 0; }
.article-body img { max-width: 100%; border-radius: var(--radius-md); }
.article-body a { color: var(--primary-color); border-bottom: 1px dashed; }
.article-body a:hover { border-bottom-style: solid; }
.article-body table { width: 100%; border-collapse: collapse; border: 1px solid var(--glass-border); border-radius: var(--radius-sm); margin: var(--spacing-md) 0; }
.article-body th { background: var(--background-code); font-family: var(--font-mono); color: var(--primary-color); border: 1px solid var(--glass-border); padding: 6px 13px; text-align: left; }
.article-body td { border: 1px solid var(--glass-border); padding: 6px 13px; text-align: left; }
.article-body blockquote { border-left: 3px solid var(--primary-color); background: var(--primary-light); padding: var(--spacing-sm) var(--spacing-md); border-radius: 0 var(--radius-sm) var(--radius-sm) 0; color: var(--text-secondary); margin: var(--spacing-md) 0; }
.article-body blockquote > :last-child { margin-bottom: 0; }
.article-body ul, .article-body ol { padding-left: 1.8em; margin-bottom: var(--spacing-md); }
.article-body li { margin: 6px 0; }
/* 文章列表卡片化（有序列表，序号 01/02/...） */
.article-body ol { list-style: none; padding-left: 0; counter-reset: article; }
.article-body ol > li {
  counter-increment: article;
  display: flex;
  align-items: baseline;
  gap: 12px;
  padding: 10px 14px;
  margin: 0 0 var(--spacing-sm);
  border: 1px solid var(--glass-border);
  border-radius: var(--radius-md);
  transition: var(--transition);
}
.article-body ol > li::before {
  content: counter(article, decimal-leading-zero);
  font-family: var(--font-mono);
  font-size: var(--font-size-sm);
  color: var(--primary-color);
  opacity: 0.7;
  flex-shrink: 0;
}
.article-body ol > li a { flex: 1; min-width: 0; border-bottom: none; }
.article-body ol > li a:hover { border-bottom: none; }
.article-body ol > li:hover { background: var(--primary-light); border-color: var(--primary-color); }
.article-body .mermaid { text-align: center; margin: var(--spacing-lg) 0; }

/* ===== Footer ===== */
.footer {
  position: relative;
  z-index: 1;
  background: var(--background-secondary);
  border-top: 1px solid var(--glass-border);
  padding: var(--spacing-md) 0;
}
.footer-bottom {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: var(--font-size-xs);
  font-family: var(--font-mono);
  color: var(--text-secondary);
}
.footer-bottom p { margin: 0; }
.records { display: flex; gap: var(--spacing-md); }
.record-link { color: var(--text-secondary); }
.record-link:hover { color: var(--primary-color); text-shadow: 0 0 8px var(--glow-cyan); }

/* ===== 滚动条 / 选中文本 ===== */
::-webkit-scrollbar { width: 8px; height: 8px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: var(--glass-border); border-radius: 4px; }
::-webkit-scrollbar-thumb:hover { background: var(--primary-color); }
::selection { background: var(--primary-color); color: #ffffff; }
[data-theme="dark"] ::selection { color: var(--background-color); }

/* ===== 可访问性降级 ===== */
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
}

/* ===== 响应式 ===== */
@media (max-width: 768px) {
  .page-layout { flex-direction: column; gap: var(--spacing-md); }
  .sidebar { width: auto; position: static; max-height: none; padding: var(--spacing-md); }
  .sidebar-menu { overflow-y: visible; flex: none; }
  .sidebar-link::before { display: none; }
  .article-card { padding: var(--spacing-md); }
  .hero-title { font-size: 2.25rem; }
}
""")

# 防闪烁主题脚本（与 Hello Blog 共享 hello-null-theme，主题偏好跨站一致）
THEME_INIT_SCRIPT = r"""(function () {
    try {
      var stored = localStorage.getItem('hello-null-theme');
      var systemLight = window.matchMedia('(prefers-color-scheme: light)').matches;
      var theme = stored || (systemLight ? 'light' : 'dark');
      document.documentElement.setAttribute('data-theme', theme);
    } catch (e) {
      document.documentElement.setAttribute('data-theme', 'light');
    }
  })();"""

THEME_TOGGLE_SCRIPT = r"""function toggleTheme() {
    try {
      var current = document.documentElement.getAttribute('data-theme');
      var next = current === 'dark' ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', next);
      localStorage.setItem('hello-null-theme', next);
    } catch (e) {}
  }"""

# Mermaid 按需加载（页面存在 .mermaid 元素时才加载）
MERMAID_SCRIPT = r"""(function () {
    if (!document.querySelector('.mermaid')) return;
    var s = document.createElement('script');
    s.src = 'https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js';
    s.onload = function () {
      mermaid.initialize({
        startOnLoad: false,
        flowchart: { useMaxWidth: true, htmlLabels: true, curve: 'basis' },
        securityLevel: 'loose',
        theme: 'default'
      });
      mermaid.run({ nodes: document.querySelectorAll('.mermaid') });
    };
    document.body.appendChild(s);
  })();"""


SUN_ICON = ('<svg class="icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
            '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41'
            'M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>')

MOON_ICON = ('<svg class="icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
             'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
             '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>')


PAGE_TEMPLATE = string.Template(r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>$title</title>
<link rel="icon" type="image/svg+xml" href="${assets_prefix}favicon.svg">
<style type="text/css">
$site_css
$pygments_css
</style>
<script>$theme_init</script>
</head>
<body>
<div class="layout">
  <div class="glow-orb cyan" aria-hidden="true"></div>
  <div class="glow-orb purple" aria-hidden="true"></div>

  <header class="header">
    <div class="container header-inner">
      <a href="$index_href" class="brand">
        <img src="${assets_prefix}favicon.svg" class="logo" alt="Hello Wiki" />
        <span class="brand-text">Hello Wiki</span>
      </a>
      <div class="header-right">
        <nav class="nav">
          <a href="$index_href" class="nav-link$home_active">首页</a>
          <a href="$blog_url" target="_blank" rel="noopener" class="nav-link">博客</a>
          <a href="$repo_url" target="_blank" rel="noopener" class="nav-link">GitHub</a>
        </nav>
        <button class="theme-toggle" onclick="toggleTheme()" aria-label="切换主题">
          $icon_sun
          $icon_moon
        </button>
      </div>
    </div>
  </header>

  <main class="main">
    <div class="container">
$body
    </div>
  </main>

  <footer class="footer">
    <div class="container footer-bottom">
      <p>&copy; 2026 dkbnull. All rights reserved.</p>
      <div class="records">
        <a href="$repo_url" target="_blank" rel="noopener noreferrer" class="record-link">GitHub</a>
        <a href="https://gitee.com/dkbnull/hello-wiki" target="_blank" rel="noopener noreferrer" class="record-link">Gitee</a>
        <a href="$blog_url" target="_blank" rel="noopener noreferrer" class="record-link">Blog</a>
      </div>
    </div>
  </footer>
</div>
<script>$theme_toggle</script>
<script>$mermaid_script</script>
</body>
</html>
""")


# --------------------------------------------------------------------------- #
# 页面渲染
# --------------------------------------------------------------------------- #
def rewrite_md_links(body):
    """将 HTML 内指向相对 .md 文件的链接重写为对应 .html。"""
    def repl(match):
        href, anchor = match.group(1), match.group(2) or ""
        # 跳过页内锚点、绝对链接（scheme://、/ 开头）
        if href.startswith("#"):
            return match.group(0)
        if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", href) or href.startswith("/"):
            return match.group(0)
        return 'href="{0}.html{1}"'.format(href[:-3], anchor)
    return re.sub(r'href="([^"]*\.md)(#[^"]*)?"', repl, body)


def render_page(title, prefix, body, pygments_css="", home_active=False):
    return PAGE_TEMPLATE.substitute(
        title=title,
        assets_prefix=prefix + "assets/",
        index_href=prefix + "index.html",
        home_active=" active" if home_active else "",
        site_css=SITE_CSS.substitute(),
        pygments_css=pygments_css,
        theme_init=THEME_INIT_SCRIPT,
        theme_toggle=THEME_TOGGLE_SCRIPT,
        mermaid_script=MERMAID_SCRIPT,
        icon_sun=SUN_ICON,
        icon_moon=MOON_ICON,
        blog_url=BLOG_URL,
        repo_url=REPO_URL,
        body=body,
    )


def render_sidebar(prefix, active_dir):
    items = []
    for directory, name, _desc, icon in CATEGORIES:
        icon_html = ('<img class="icon" src="{0}assets/icons/{1}" alt="">'.format(prefix, icon)
                     if icon else
                     '<span class="icon-letter">{0}</span>'.format(name[0]))
        active = " active" if directory == active_dir else ""
        items.append(
            '<li><a class="sidebar-link{0}" href="{1}{2}/README.html">{3}'
            '<span class="name">{4}</span><span class="count">{5}</span></a></li>'.format(
                active, prefix, directory, icon_html, name, ARTICLE_COUNTS[directory]))
    return ('<aside class="sidebar"><h2 class="sidebar-title">'
            '<span class="title-marker"></span>分类</h2>'
            '<ul class="sidebar-menu">{0}</ul></aside>'.format("\n".join(items)))


def render_home():
    parts = ['<div class="home">',
             '<section class="hero">',
             '<h1 class="hero-title">Hello Wiki</h1>',
             '<p class="hero-sub">// 个人技术知识库</p>',
             '<p class="hero-desc">按技术领域分类组织，涵盖编程语言、后端开发、前端、移动端、'
             '数据技术、基础设施与运维、计算机科学基础、软件工程与架构等方向。</p>',
             '</section>']
    for group_name, dirs in GROUPS:
        cards = []
        for directory in dirs:
            _, name, desc, icon = CATEGORY_MAP[directory]
            icon_html = ('<img class="card-icon" src="assets/icons/{0}" alt="">'.format(icon)
                         if icon else
                         '<span class="icon-letter">{0}</span>'.format(name[0]))
            cards.append(
                '<a class="card category-card" href="{0}/README.html">{1}'
                '<div class="card-text"><span class="card-name">{2}</span>'
                '<span class="card-desc">{3}</span></div>'
                '<span class="card-count">{4} 篇</span></a>'.format(
                    directory, icon_html, name, desc, ARTICLE_COUNTS[directory]))
        parts.append(
            '<div class="category-group"><h2 class="group-title">{0}</h2>'
            '<div class="category-grid">{1}</div></div>'.format(group_name, "\n".join(cards)))
    parts.append('</div>')
    return "\n".join(parts)


def render_readme_page(md_path, out_path):
    """目录 README.md → 索引页（Sidebar + 文章正文）。"""
    with open(md_path, "r", encoding="utf-8") as f:
        md_text = f.read()
    body = rewrite_md_links(md2html.convert_md_to_html(md_text))
    prefix = "../" if os.path.dirname(out_path) != OUTPUT_DIR else ""
    rel = os.path.relpath(out_path, OUTPUT_DIR)
    active_dir = rel.replace("\\", "/").split("/")[0]
    pygments_css = md2html.build_pygments_css()
    sidebar = render_sidebar(prefix, active_dir)
    page_body = '<div class="page-layout">\n{0}\n<article class="article-card">' \
                '<div class="article-body">{1}</div></article>\n</div>'.format(sidebar, body)
    title = CATEGORY_MAP[active_dir][1] if active_dir in CATEGORY_MAP \
        else os.path.splitext(os.path.basename(md_path))[0]
    html_doc = render_page(title, prefix, page_body, pygments_css=pygments_css)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html_doc)


# --------------------------------------------------------------------------- #
# 构建流程
# --------------------------------------------------------------------------- #
def count_articles():
    counts = {}
    for directory, *_ in CATEGORIES:
        path = os.path.join(ROOT, directory)
        if os.path.isdir(path):
            counts[directory] = len([
                f for f in os.listdir(path)
                if f.lower().endswith(".md") and f != "README.md"])
        else:
            counts[directory] = 0
    return counts


def iter_md_files():
    result = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in EXCLUDE_DIRS]
        for name in filenames:
            if name.lower().endswith(".md"):
                result.append(os.path.join(dirpath, name))
    return result


def output_path_for(md_path):
    rel = os.path.relpath(md_path, ROOT)
    return os.path.join(OUTPUT_DIR, os.path.splitext(rel)[0] + ".html")


def copy_assets():
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in EXCLUDE_DIRS]
        for name in filenames:
            if name.lower().endswith(".md") or name in EXCLUDE_FILES:
                continue
            src = os.path.join(dirpath, name)
            dst = os.path.join(OUTPUT_DIR, os.path.relpath(src, ROOT))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)


def build():
    global ARTICLE_COUNTS
    ARTICLE_COUNTS = count_articles()

    if os.path.exists(OUTPUT_DIR):
        shutil.rmtree(OUTPUT_DIR)
    os.makedirs(OUTPUT_DIR)

    md_files = iter_md_files()
    print("共 {0} 个 Markdown 文件待处理。".format(len(md_files)))
    success = 0
    failed = []
    for md_path in md_files:
        rel = os.path.relpath(md_path, ROOT)
        try:
            out_path = output_path_for(md_path)
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            if os.path.basename(md_path) == "README.md" and os.path.dirname(md_path) != ROOT:
                # 目录 README → 索引页
                render_readme_page(md_path, out_path)
            else:
                # 其他文章 → md2html 模板
                with open(md_path, "r", encoding="utf-8") as f:
                    md_text = f.read()
                title = os.path.splitext(os.path.basename(md_path))[0]
                body = rewrite_md_links(md2html.convert_md_to_html(md_text))
                html_doc = md2html.HTML_TEMPLATE.format(
                    title=title,
                    body=body,
                    base_css=md2html.BASE_CSS,
                    pygments_css=md2html.build_pygments_css(),
                )
                with open(out_path, "w", encoding="utf-8") as f:
                    f.write(html_doc)
            success += 1
        except Exception as e:  # noqa: BLE001
            print("  [FAIL] {0} -> {1}".format(rel, e))
            failed.append(rel)

    # 首页
    index_path = os.path.join(OUTPUT_DIR, "index.html")
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(render_page("Hello Wiki", "", render_home(), home_active=True))
    print("  [OK] index.html")

    copy_assets()
    with open(os.path.join(OUTPUT_DIR, ".nojekyll"), "w", encoding="utf-8") as f:
        f.write("")

    print("\n构建完成：成功 {0} 个，失败 {1} 个，输出目录 _site。".format(success, len(failed)))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(build())
