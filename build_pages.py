#!/usr/bin/env python
# -*- coding: utf-8 -*-
r"""
GitHub Pages 构建脚本：将仓库 Markdown 构建为静态站点，输出到 _site 目录。

- 首页 index.html 按分类卡片网格生成（终端科技风 + 玻璃拟态 + 双主题）
- 各目录 README.md 转换为索引页：左侧分类导航 Sidebar + 文章正文
- 文章页含 Header 导航、本页目录（Outline）、深色代码块与复制按钮
- 构建期生成全文搜索索引 search-index.js，前端搜索弹窗按需加载
- 文章内相对 .md 链接重写为对应 .html
- 复制图片、图标等资源，生成 .nojekyll

依赖：
- Markdown、Pygments（见 requirements.txt）

用法：
    python build_pages.py
"""

import html
import json
import os
import re
import shutil
import string
import sys

import markdown

ROOT = os.path.dirname(os.path.abspath(__file__))

# 构建时跳过的目录（隐藏目录、虚拟环境、构建输出等）
EXCLUDE_DIRS = {".git", ".github", ".idea", ".venv", "__pycache__", ".screenshots", "_site"}
# 不复制进站点的文件（构建脚本与依赖清单）
EXCLUDE_FILES = {"build_pages.py", "requirements.txt", ".gitignore"}

# 站点输出目录
OUTPUT_DIR = os.path.join(ROOT, "_site")

REPO_URL = "https://github.com/dkbnull/hello-wiki"
BLOG_URL = "https://blog.wbnull.cn/"

# 分类数据：(目录, 显示名, 描述, 图标)
CATEGORIES = [
    ("01-Java", "Java", "Java 语言基础与进阶实践", "java.svg"),
    ("02-Python", "Python", "Python 语言学习与实践", ""),
    ("03-Dart", "Dart", "Dart 语言学习与实践", ""),
    ("10-SpringBoot", "Spring Boot", "Spring Boot 框架从入门到进阶系列教程", "springboot.svg"),
    ("11-SpringCloud", "Spring Cloud", "Spring Cloud 微服务架构系列教程", "springcloud.svg"),
    ("20-Vue", "Vue", "Vue.js 框架学习与原理剖析", "vue.svg"),
    ("30-Android", "Android", "Android 应用开发实践", "android.svg"),
    ("40-Database", "Database", "MySQL、PostgreSQL、SQL Server 实践", "database.svg"),
    ("41-Redis", "Redis", "Redis 内存数据库学习笔记", "redis.svg"),
    ("50-Linux", "Linux", "Linux 系统运维实践", "linux.svg"),
    ("51-Docker", "Docker", "Docker 容器技术实践", "docker.svg"),
    ("99-Misc", "Misc", "未归类的技术实践与工具使用", "misc.svg"),
]
CATEGORY_MAP = {c[0]: c for c in CATEGORIES}

# 分组（首页展示顺序）
GROUPS = [
    ("编程语言", ["01-Java", "02-Python", "03-Dart"]),
    ("后端开发", ["10-SpringBoot", "11-SpringCloud"]),
    ("前端开发", ["20-Vue"]),
    ("移动端开发", ["30-Android"]),
    ("数据技术", ["40-Database", "41-Redis"]),
    ("基础设施与运维", ["50-Linux", "51-Docker"]),
    ("开发工具与杂项", ["99-Misc"]),
]

# 分类索引页每页文章数（超出分页）
PAGE_SIZE = 10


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
.nav-dropdown { position: relative; }
.dropdown-btn {
  background: none;
  border: none;
  padding: 0;
  font-family: inherit;
  font-size: var(--font-size-sm);
  font-weight: 500;
  color: var(--text-color);
  opacity: 0.65;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 4px;
}
.dropdown-btn .arrow { font-size: 16px; opacity: 0.7; line-height: 1; }
.nav-dropdown:hover .dropdown-btn, .nav-dropdown:focus-within .dropdown-btn { color: var(--primary-color); opacity: 1; }
.dropdown-menu {
  position: absolute;
  top: calc(100% + 8px);
  left: 50%;
  transform: translate(-50%, 4px);
  min-width: 130px;
  background: var(--background-secondary);
  border: 1px solid var(--glass-border);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-lg);
  padding: 6px;
  opacity: 0;
  visibility: hidden;
  transition: var(--transition);
  z-index: 110;
}
.nav-dropdown:hover .dropdown-menu, .nav-dropdown:focus-within .dropdown-menu { opacity: 1; visibility: visible; transform: translate(-50%, 0); }
.dropdown-menu a { display: flex; align-items: center; gap: 6px; padding: 6px 12px; font-size: var(--font-size-sm); color: var(--text-color); border-radius: var(--radius-sm); }
.dropdown-menu a .ext-mark { margin-left: auto; font-size: var(--font-size-xs); color: var(--text-tertiary); transition: var(--transition); }
.dropdown-menu a:hover .ext-mark { color: var(--primary-color); }
.dropdown-menu a:hover { background: var(--primary-light); color: var(--primary-color); text-shadow: none; }
.nav-icon { display: flex; align-items: center; color: var(--text-color); opacity: 0.65; }
.nav-icon:hover { color: var(--text-color); opacity: 1; text-shadow: none; }
.nav-icon svg { width: 24px; height: 24px; }

/* ===== 搜索 ===== */
.search-btn {
  display: flex;
  align-items: center;
  gap: var(--spacing-sm);
  height: 36px;
  padding: 0 var(--spacing-md);
  background: var(--glass-bg);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  border: 1px solid var(--glass-border);
  border-radius: var(--radius-md);
  color: var(--text-color);
  font-family: inherit;
  font-size: var(--font-size-sm);
  cursor: pointer;
  transition: var(--transition);
}
.search-btn:hover { border-color: var(--primary-color); color: var(--primary-color); }
.search-btn svg { width: 16px; height: 16px; flex-shrink: 0; }
.search-btn .search-kbd {
  font-family: var(--font-mono);
  font-size: var(--font-size-xs);
  color: var(--text-tertiary);
  border: 1px solid var(--glass-border);
  border-radius: var(--radius-sm);
  padding: 1px 6px;
  background: var(--background-code);
}
.search-mask {
  position: fixed;
  inset: 0;
  z-index: 200;
  background: rgba(15, 23, 42, 0.5);
  backdrop-filter: blur(4px);
  -webkit-backdrop-filter: blur(4px);
  display: flex;
  align-items: flex-start;
  justify-content: center;
  padding: 12vh var(--spacing-md) 0;
}
.search-mask[hidden] { display: none; }
.search-modal {
  width: 640px;
  max-width: 100%;
  max-height: 70vh;
  display: flex;
  flex-direction: column;
  background: var(--background-secondary);
  border: 1px solid var(--glass-border);
  border-radius: var(--radius-xl);
  box-shadow: var(--shadow-lg);
  overflow: hidden;
}
.search-box {
  display: flex;
  align-items: center;
  gap: var(--spacing-sm);
  padding: var(--spacing-md);
  border-bottom: 1px solid var(--glass-border);
}
.search-box svg { width: 18px; height: 18px; color: var(--text-tertiary); flex-shrink: 0; }
.search-box input {
  flex: 1;
  border: none;
  outline: none;
  background: transparent;
  color: var(--text-color);
  font-family: inherit;
  font-size: var(--font-size-lg);
}
.search-box input::placeholder { color: var(--text-tertiary); }
.search-esc {
  font-family: var(--font-mono);
  font-size: var(--font-size-xs);
  color: var(--text-tertiary);
  border: 1px solid var(--glass-border);
  border-radius: var(--radius-sm);
  padding: 2px 6px;
}
.search-results { overflow-y: auto; padding: var(--spacing-sm); }
.search-item {
  display: block;
  padding: var(--spacing-sm) var(--spacing-md);
  border-radius: var(--radius-md);
  color: var(--text-color);
}
.search-item:hover, .search-item.active { background: var(--primary-light); text-shadow: none; }
.search-item .s-title { font-size: var(--font-size-sm); font-weight: 600; color: var(--text-color); }
.search-item.active .s-title, .search-item:hover .s-title { color: var(--primary-color); }
.search-item .s-section { font-size: var(--font-size-xs); color: var(--text-tertiary); margin-left: var(--spacing-sm); }
.search-item .s-hint {
  font-size: var(--font-size-xs);
  color: var(--text-secondary);
  margin-top: 2px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.search-item .s-hint mark { background: var(--primary-light); color: var(--primary-color); padding: 0 2px; border-radius: 2px; }
.search-empty { padding: var(--spacing-xl); text-align: center; color: var(--text-tertiary); font-size: var(--font-size-sm); }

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
.card-name {
  font-size: var(--font-size-base);
  font-weight: 600;
  transition: var(--transition);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.card-desc {
  font-size: var(--font-size-sm);
  color: var(--text-secondary);
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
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
.article-body h3 { font-size: 1.25rem; }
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
.article-body a { color: var(--primary-color); }
/* 表格（VitePress 风格：细边框、舒适间距、行 hover） */
.article-body table { width: 100%; border-collapse: collapse; margin: var(--spacing-md) 0; }
.article-body th, .article-body td { border: 1px solid var(--glass-border); padding: 8px 16px; text-align: left; }
.article-body th { background: var(--background-code); font-weight: 600; }
.article-body tbody tr { transition: background 0.15s ease; }
.article-body tbody tr:hover { background: var(--primary-light); }

/* 代码块（VitePress 风格：深色底、语言标签、复制按钮） */
.vp-code { position: relative; margin: var(--spacing-md) 0; border-radius: var(--radius-md); overflow: hidden; }
.vp-code .codehilite, .vp-code > pre {
  margin: 0;
  border: none;
  border-radius: 0;
  background: #0d1117;
  padding: 14px 16px;
}
.vp-code > pre code { color: #c9d1d9; }
.code-lang {
  position: absolute;
  right: 10px;
  bottom: 8px;
  font-family: var(--font-mono);
  font-size: var(--font-size-xs);
  color: rgba(235, 235, 245, 0.38);
  pointer-events: none;
  user-select: none;
  z-index: 1;
}
.copy-btn {
  position: absolute;
  top: 8px;
  right: 8px;
  z-index: 2;
  width: 28px;
  height: 28px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: var(--radius-sm);
  color: rgba(235, 235, 245, 0.6);
  cursor: pointer;
  opacity: 0;
  transition: var(--transition);
}
.vp-code:hover .copy-btn, .copy-btn:focus-visible { opacity: 1; }
.copy-btn:hover { background: rgba(255, 255, 255, 0.16); color: #ffffff; }
.copy-btn.copied { color: var(--primary-hover); border-color: var(--primary-hover); opacity: 1; }
.copy-btn svg { width: 15px; height: 15px; }
.article-body blockquote { border-left: 3px solid var(--primary-color); background: var(--primary-light); padding: var(--spacing-sm) var(--spacing-md); border-radius: 0 var(--radius-sm) var(--radius-sm) 0; color: var(--text-secondary); margin: var(--spacing-md) 0; }
.article-body blockquote > :last-child { margin-bottom: 0; }
.article-body ul, .article-body ol { padding-left: 1.8em; margin-bottom: var(--spacing-md); }
.article-body li { margin: 6px 0; }
/* 文章列表卡片化（仅索引页，序号 01/02/...） */
.article-card .article-body ol { list-style: none; padding-left: 0; counter-reset: article; }
.article-card .article-body ol > li {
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
.article-card .article-body ol > li::before {
  content: counter(article, decimal-leading-zero);
  font-family: var(--font-mono);
  font-size: var(--font-size-sm);
  color: var(--primary-color);
  opacity: 0.7;
  flex-shrink: 0;
}
.article-card .article-body ol > li a { flex: 1; min-width: 0; border-bottom: none; }
.article-card .article-body ol > li a:hover { border-bottom: none; }
.article-card .article-body ol > li:hover { background: var(--primary-light); border-color: var(--primary-color); }
.article-body .mermaid { text-align: center; margin: var(--spacing-lg) 0; }

/* ===== 文章页固定一屏（header + 容器 + footer 均在视口内，内部各自滚动） ===== */
body.page-doc { overflow: hidden; }
body.page-doc .layout { height: 100vh; }
body.page-doc .main { flex: 1; min-height: 0; overflow: hidden; display: flex; }
body.page-doc .main .container { flex: 1; display: flex; flex-direction: column; }

/* ===== 文章页布局（正文与目录视觉相连、各自独立滚动） ===== */
.doc-layout {
  display: flex;
  width: 1100px;
  max-width: 100%;
  margin: var(--spacing-md) auto;
  flex: 1;
  min-height: 0;
  background: var(--background-secondary);
  border: 1px solid var(--glass-border);
  border-radius: var(--radius-xl);
  overflow: hidden;
}
.doc-title {
  font-size: 1.75rem;
  font-weight: 800;
  line-height: 1.3;
  letter-spacing: -0.02em;
  margin: 0 0 var(--spacing-lg);
  text-align: center;
}
.doc-body {
  flex: 1;
  min-width: 0;
  padding: 40px var(--spacing-xl) var(--spacing-xl);
  overflow-y: auto;
}
.doc-toc {
  width: 260px;
  flex-shrink: 0;
  border-left: 1px solid var(--glass-border);
  padding: var(--spacing-lg);
  height: 100%;
  overflow-y: auto;
  display: none;
}
.doc-toc .outline-title {
  font-size: var(--font-size-xs);
  font-family: var(--font-mono);
  font-weight: 700;
  color: var(--text-color);
  letter-spacing: 0.05em;
  margin-bottom: var(--spacing-sm);
}
.doc-toc .outline-menu { list-style: none; padding: 0; margin: 0; }
.doc-toc .outline-link {
  display: block;
  font-size: var(--font-size-xs);
  line-height: 1.5;
  color: var(--text-secondary);
  padding: 4px 0 4px var(--spacing-md);
  border-left: 1px solid transparent;
  margin-left: -1px;
  transition: var(--transition);
}
.doc-toc .outline-link.level-3 { padding-left: calc(var(--spacing-md) + 14px); }
.doc-toc .outline-link:hover { color: var(--text-color); text-shadow: none; }
.doc-toc .outline-link.active { color: var(--primary-color); border-left-color: var(--primary-color); font-weight: 600; }

/* ===== 外部专栏（链接无下划线装饰） ===== */
.ext-section a { border-bottom: none !important; }
.ext-section a:hover { border-bottom: none !important; }

/* ===== 分页导航 ===== */
.pagination {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: var(--spacing-md);
  margin-top: var(--spacing-lg);
}
.pagination a, .pagination span {
  font-family: var(--font-mono);
  font-size: var(--font-size-sm);
  color: var(--text-secondary);
  padding: 6px 14px;
  border: 1px solid var(--glass-border);
  border-radius: var(--radius-md);
}
.pagination a:hover { border-color: var(--primary-color); color: var(--primary-color); text-shadow: none; }
.pagination .page-current { background: var(--primary-light); color: var(--primary-color); border-color: var(--primary-color); }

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

/* ===== 动效偏好适配 ===== */
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
}

/* ===== 响应式 ===== */
@media (min-width: 1024px) {
  .doc-toc { display: block; }
}
@media (max-width: 1023px) {
  /* 窄屏恢复整页滚动 */
  body.page-doc { overflow: auto; }
  body.page-doc .layout { height: auto; }
  body.page-doc .main { overflow: visible; display: block; }
  .doc-layout { height: auto; overflow: visible; flex: none; }
  .doc-body { overflow: visible; }
}
@media (max-width: 768px) {
  .page-layout { flex-direction: column; gap: var(--spacing-md); }
  .sidebar { width: auto; position: static; max-height: none; padding: var(--spacing-md); }
  .sidebar-menu { overflow-y: visible; flex: none; }
  .sidebar-link::before { display: none; }
  .article-card { padding: var(--spacing-md); }
  .doc-body { padding: var(--spacing-md); }
  .hero-title { font-size: 2.25rem; }
  .search-btn .search-kbd { display: none; }
  .nav-link, .dropdown-btn { font-size: var(--font-size-xs); }
}
""")

# 主题脚本：优先读取 localStorage 保存的主题，避免页面加载闪烁；与 Hello Blog 共享 hello-null-theme 键，主题偏好跨站一致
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
# 站点交互脚本：代码复制、全文搜索（构建期索引 search-index.js）、本页目录 scrollspy
SITE_SCRIPT = string.Template(r"""(function () {
  var BASE = "$base";
  var COPY_ICON = '$copy_icon';
  var COPY_OK_ICON = '$copy_ok_icon';

  /* ---------- 代码复制 ---------- */
  window.copyCode = function (btn) {
    var block = btn.closest('.vp-code');
    if (!block) return;
    var code = block.querySelector('.codehilite pre, pre');
    if (!code) return;
    var write = navigator.clipboard && navigator.clipboard.writeText
      ? navigator.clipboard.writeText(code.innerText)
      : Promise.reject();
    var done = function () {
      btn.classList.add('copied');
      btn.innerHTML = COPY_OK_ICON;
      setTimeout(function () {
        btn.classList.remove('copied');
        btn.innerHTML = COPY_ICON;
      }, 1500);
    };
    write.then(done, function () {
      var ta = document.createElement('textarea');
      ta.value = code.innerText;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      document.body.removeChild(ta);
      done();
    });
  };

  /* ---------- 全文搜索 ---------- */
  var SEARCH_MASK = document.getElementById('search-mask');
  var SEARCH_INPUT = document.getElementById('search-input');
  var SEARCH_RESULTS = document.getElementById('search-results');
  var searchIndex = null;
  var searchItems = [];
  var searchActive = -1;

  function openSearch() {
    SEARCH_MASK.hidden = false;
    document.body.style.overflow = 'hidden';
    SEARCH_INPUT.focus();
  }
  function closeSearch() {
    SEARCH_MASK.hidden = true;
    document.body.style.overflow = '';
    SEARCH_INPUT.value = '';
    renderResults([]);
  }
  function tokenize(text) {
    return text.toLowerCase().match(/[a-z0-9]+|[\u4e00-\u9fff]/g) || [];
  }
  function ensureIndex() {
    if (searchIndex) return Promise.resolve(searchIndex);
    return new Promise(function (resolve) {
      var s = document.createElement('script');
      s.src = BASE + 'search-index.js';
      s.onload = function () {
        searchIndex = window.__SEARCH_INDEX || [];
        resolve(searchIndex);
      };
      document.head.appendChild(s);
    });
  }
  function searchDocs(query) {
    var tokens = tokenize(query);
    if (!tokens.length) return [];
    var hits = [];
    for (var i = 0; i < searchIndex.length; i++) {
      var doc = searchIndex[i];
      var titleTokens = tokenize(doc.t + ' ' + (doc.s || ''));
      var bodyTokens = doc._tokens || (doc._tokens = tokenize(doc.x));
      var score = 0;
      var miss = false;
      for (var j = 0; j < tokens.length; j++) {
        var tk = tokens[j];
        var tHit = titleTokens.indexOf(tk) !== -1;
        var bCount = 0;
        for (var k = 0; k < bodyTokens.length; k++) { if (bodyTokens[k] === tk) bCount++; }
        if (!tHit && bCount === 0) { miss = true; break; }
        score += tHit ? 10 : 0;
        score += Math.min(bCount, 5);
      }
      if (!miss && score > 0) hits.push({ doc: doc, score: score });
    }
    hits.sort(function (a, b) { return b.score - a.score; });
    return hits.slice(0, 15).map(function (h) { return h.doc; });
  }
  function escapeHtml(s) {
    return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  }
  function makeHint(doc, query) {
    var text = doc.x || '';
    var tokens = tokenize(query);
    var pos = -1;
    for (var i = 0; i < tokens.length; i++) {
      pos = text.toLowerCase().indexOf(tokens[i]);
      if (pos !== -1) break;
    }
    var start = Math.max(0, pos - 30);
    var frag = text.slice(start, start + 80);
    var lower = frag.toLowerCase();
    for (var j = 0; j < tokens.length; j++) {
      var idx = lower.indexOf(tokens[j]);
      if (idx !== -1) {
        frag = escapeHtml(frag.slice(0, idx)) + '<mark>' + escapeHtml(frag.slice(idx, idx + tokens[j].length)) + '</mark>' + escapeHtml(frag.slice(idx + tokens[j].length));
        break;
      }
    }
    if (frag.indexOf('<mark>') === -1) frag = escapeHtml(frag);
    return (start > 0 ? '…' : '') + frag + '…';
  }
  function renderResults(docs) {
    searchItems = [];
    searchActive = -1;
    if (!docs.length) {
      SEARCH_RESULTS.innerHTML = '<div class="search-empty">输入关键字搜索全站文章</div>';
      return;
    }
    for (var i = 0; i < docs.length; i++) {
      var doc = docs[i];
      var el = document.createElement('a');
      el.className = 'search-item';
      el.href = BASE + doc.p + (doc.a ? '#' + doc.a : '');
      // 分类索引页在当前页打开，文章页新标签打开
      if (!/^README(-\d+)?\.html/.test(doc.p)) el.target = '_blank';
      el.innerHTML = '<span class="s-title">' + escapeHtml(doc.t) + '</span>'
        + (doc.s ? '<span class="s-section">' + escapeHtml(doc.s) + '</span>' : '')
        + '<div class="s-hint">' + makeHint(doc, SEARCH_INPUT.value) + '</div>';
      SEARCH_RESULTS.appendChild(el);
      searchItems.push(el);
    }
    setActive(0);
  }
  function setActive(idx) {
    if (!searchItems.length) return;
    if (searchActive >= 0) searchItems[searchActive].classList.remove('active');
    searchActive = (idx + searchItems.length) % searchItems.length;
    var el = searchItems[searchActive];
    el.classList.add('active');
    if (el.scrollIntoViewIfNeeded) el.scrollIntoViewIfNeeded(false);
    else el.scrollIntoView({ block: 'nearest' });
  }
  function onSearchKey(e) {
    if (!searchItems.length) return;
    if (e.key === 'ArrowDown') { e.preventDefault(); setActive(searchActive + 1); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); setActive(searchActive - 1); }
    else if (e.key === 'Enter' && searchActive >= 0) { e.preventDefault(); searchItems[searchActive].click(); }
  }
  function onSearchInput() {
    var query = SEARCH_INPUT.value.trim();
    if (!query) { renderResults([]); return; }
    renderResults(searchDocs(query));
  }
  var searchBtn = document.querySelector('.search-btn');
  if (SEARCH_MASK && searchBtn) {
    searchBtn.addEventListener('click', function () { ensureIndex().then(openSearch); });
    SEARCH_MASK.addEventListener('click', function (e) { if (e.target === SEARCH_MASK) closeSearch(); });
    SEARCH_INPUT.addEventListener('input', onSearchInput);
    SEARCH_INPUT.addEventListener('keydown', onSearchKey);
    document.addEventListener('keydown', function (e) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); ensureIndex().then(openSearch); }
      else if (e.key === 'Escape' && !SEARCH_MASK.hidden) closeSearch();
    });
  }

  /* ---------- 本页目录 scrollspy ---------- */
  var outlineLinks = document.querySelectorAll('.outline-link');
  if (outlineLinks.length) {
    var headMap = [];
    for (var n = 0; n < outlineLinks.length; n++) {
      var id = outlineLinks[n].getAttribute('href').slice(1);
      var h = document.getElementById(id);
      if (h) headMap.push([h, outlineLinks[n]]);
    }
    var updateSpy = function () {
      var current = null;
      for (var m = 0; m < headMap.length; m++) {
        if (headMap[m][0].getBoundingClientRect().top <= 90) current = headMap[m];
        else break;
      }
      for (var q = 0; q < headMap.length; q++) headMap[q][1].classList.remove('active');
      if (current) current[1].classList.add('active');
    };
    var scrollContainer = document.querySelector('.doc-body');
    var scrollTarget = scrollContainer || window;
    scrollTarget.addEventListener('scroll', updateSpy, { passive: true });
    updateSpy();
  }
})();""")

COPY_ICON = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
             'stroke-linecap="round" stroke-linejoin="round">'
             '<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>')
COPY_OK_ICON = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" '
                'stroke-linecap="round" stroke-linejoin="round"><path d="M20 6L9 17l-5-5"/></svg>')

SEARCH_ICON = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
               'stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M21 21l-4.35-4.35"/></svg>')

GITHUB_ICON = ('<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M10.226 17.284c-2.965-.36'
               '-5.054-2.493-5.054-5.256 0-1.123.404-2.336 1.078-3.144-.292-.741-.247-2.314.09-2.965.898-.112 '
               '2.111.36 2.83 1.01.853-.269 1.752-.404 2.853-.404 1.1 0 1.999.135 2.807.382.696-.629 1.932-1.1 '
               '2.83-.988.315.606.36 2.179.067 2.942.72.854 1.101 2 1.101 3.167 0 2.763-2.089 4.852-5.098 '
               '5.234.763.494 1.28 1.572 1.28 2.807v2.336c0 .674.561 1.056 1.235.786 4.066-1.55 7.255-5.615 '
               '7.255-10.646C23.5 6.188 18.334 1 11.978 1 5.62 1 .5 6.188.5 12.545c0 4.986 3.167 9.12 7.435 '
               '10.669.606.225 1.19-.18 1.19-.786V20.63a2.9 2.9 0 0 1-1.078.224c-1.483 0-2.359-.808-2.987-2.313'
               '-.247-.607-.517-.966-1.034-1.033-.27-.023-.359-.135-.359-.27 0-.27.45-.471.898-.471.652 0 1.213'
               '.404 1.797 1.235.45.651.921.943 1.483.943.561 0 .92-.202 1.437-.719.382-.381.674-.718.944-.943"/></svg>')

GITEE_ICON = ('<svg viewBox="0 0 1024 1024" fill="currentColor" aria-hidden="true"><path d="M512 1024C229.248 1024 '
              '0 794.752 0 512S229.248 0 512 0s512 229.248 512 512-229.248 512-512 512z m259.168-569.344H480.512c'
              '-14.528 0-26.304 11.776-26.304 26.304v29.568c0 14.528 11.776 26.304 26.304 26.304h200.832c14.528 0 '
              '26.304 11.776 26.304 26.304v49.408c0 43.264-35.072 78.336-78.336 78.336H369.92c-14.528 0-26.304'
              '-11.776-26.304-26.304V415.872c0-43.264 35.072-78.336 78.336-78.336h349.184c14.528 0 26.304-11.776 '
              '26.304-26.304v-56.704c0-43.264-35.072-78.336-78.336-78.336H422.208c-96.448 0-174.592 78.144-174.592 '
              '174.592v352.128c0 96.448 78.144 174.592 174.592 174.592h208.384c96.448 0 174.592-78.144 174.592'
              '-174.592V481.152c0-14.528-11.776-26.304-26.304-26.304z"/></svg>')


SUN_ICON = ('<svg class="icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
            '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41'
            'M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>')

MOON_ICON = ('<svg class="icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
             'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
             '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>')


GITEE_URL = "https://gitee.com/dkbnull/hello-wiki"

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
<body class="$body_class">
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
        <button class="search-btn" type="button" aria-label="搜索">
          $search_icon
          <span>搜索</span>
          <span class="search-kbd">Ctrl K</span>
        </button>
        <nav class="nav">
          <a href="$index_href" class="nav-link$home_active">首页</a>
          <a href="$blog_url" target="_blank" rel="noopener" class="nav-link">博客</a>
          <div class="nav-dropdown">
            <button type="button" class="dropdown-btn">仓库 <span class="arrow">&#9662;</span></button>
            <div class="dropdown-menu">
              <a href="$repo_url" target="_blank" rel="noopener noreferrer">GitHub <span class="ext-mark">&#8599;</span></a>
              <a href="$gitee_url" target="_blank" rel="noopener noreferrer">Gitee <span class="ext-mark">&#8599;</span></a>
            </div>
          </div>
        </nav>
        <a href="$repo_url" target="_blank" rel="noopener noreferrer" class="nav-icon" aria-label="GitHub 仓库">$github_icon</a>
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
        <a href="$gitee_url" target="_blank" rel="noopener noreferrer" class="record-link">Gitee</a>
        <a href="$blog_url" target="_blank" rel="noopener noreferrer" class="record-link">Blog</a>
      </div>
    </div>
  </footer>
</div>

<div class="search-mask" id="search-mask" hidden>
  <div class="search-modal">
    <div class="search-box">
      $search_icon
      <input id="search-input" type="text" placeholder="搜索文章…" autocomplete="off">
      <span class="search-esc">ESC</span>
    </div>
    <div class="search-results" id="search-results"></div>
  </div>
</div>

<script>$theme_init</script>
<script>$theme_toggle</script>
<script>$site_script</script>
<script>$mermaid_script</script>
</body>
</html>
""")


# --------------------------------------------------------------------------- #
# Markdown 转换（Mermaid 占位、代码高亮配置）
# --------------------------------------------------------------------------- #
def convert_md_to_html(md_text):
    """将 Markdown 文本转换为 HTML body 片段（含 Mermaid 占位恢复）。"""
    mermaid_blocks = []

    def save_mermaid(match):
        idx = len(mermaid_blocks)
        mermaid_blocks.append(match.group(1))
        # 用占位 div，前后留空行确保 markdown 作为 HTML 块透传
        return '\n\n<div class="mermaid-placeholder" data-index="{0}"></div>\n\n'.format(idx)

    # 预处理 mermaid 代码块（支持 ``` 与 ~~~ 两种围栏）
    md_text = re.sub(r'```mermaid\s*\n(.*?)\n```', save_mermaid, md_text, flags=re.DOTALL)
    md_text = re.sub(r'~~~mermaid\s*\n(.*?)\n~~~', save_mermaid, md_text, flags=re.DOTALL)

    md = markdown.Markdown(
        extensions=["fenced_code", "codehilite", "tables", "sane_lists", "nl2br"],
        extension_configs={
            "codehilite": {
                "guess_lang": False,
                "css_class": "codehilite",
                "linenums": False,
            }
        },
    )
    body = md.convert(md_text)

    # 恢复 mermaid 块
    def restore_mermaid(match):
        idx = int(match.group(1))
        code = mermaid_blocks[idx]
        escaped = html.escape(code)
        return '<div class="mermaid">{0}</div>'.format(escaped)

    body = re.sub(
        r'<div class="mermaid-placeholder" data-index="(\d+)"></div>',
        restore_mermaid,
        body,
    )
    return body


# --------------------------------------------------------------------------- #
# 正文处理
# --------------------------------------------------------------------------- #
FENCE_OPEN_RE = re.compile(r"^(`{3,}|~{3,})\s*([A-Za-z0-9_+#.-]*)\s*$")
CODE_BLOCK_RE = re.compile(r'<div class="codehilite">.*?</div>|<pre>.*?</pre>', re.S)
TAG_RE = re.compile(r"<[^>]+>")

_DARK_PYGMENTS_CSS = None


def build_dark_pygments_css():
    """深色代码块配色（VitePress 风格，构建期缓存）。"""
    global _DARK_PYGMENTS_CSS
    if _DARK_PYGMENTS_CSS is None:
        from pygments.formatters import HtmlFormatter
        formatter = HtmlFormatter(style="github-dark", css_class="codehilite")
        _DARK_PYGMENTS_CSS = formatter.get_style_defs(".codehilite")
    return _DARK_PYGMENTS_CSS


def fence_langs(md_text):
    """按出现顺序提取代码围栏语言（mermaid 块由转换预处理移除，不入列）。"""
    langs = []
    fence = None
    for line in md_text.splitlines():
        m = FENCE_OPEN_RE.match(line)
        if fence is None:
            if m:
                fence = m.group(1)[0]
                lang = m.group(2).lower()
                if lang and lang != "mermaid":
                    langs.append(lang)
        elif m and m.group(1)[0] == fence and not m.group(2):
            fence = None
    return langs


def wrap_code_blocks(body, langs):
    """代码块包装 VitePress 风格容器：深色底 + 语言标签 + 复制按钮。"""
    queue = list(langs)

    def repl(match):
        block = match.group(0)
        lang = queue.pop(0) if queue and block.startswith('<div class="codehilite"') else "text"
        return ('<div class="vp-code" data-lang="{0}">'
                '<button class="copy-btn" type="button" onclick="copyCode(this)" aria-label="复制代码">{1}</button>{2}'
                '<span class="code-lang">{0}</span></div>'.format(lang, COPY_ICON, block))

    return CODE_BLOCK_RE.sub(repl, body)


def add_heading_ids(body):
    """为 h2/h3 注入页内锚点 id，返回 (body, outline)。outline 元素：(层级, 标题, id)。"""
    outline = []
    used = set()

    def repl(match):
        level, attrs, text = match.group(1), match.group(2), match.group(3)
        plain = strip_tags(text)
        slug = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "-", plain.lower()).strip("-") or "section"
        base, i = slug, 2
        while slug in used:
            slug = "{0}-{1}".format(base, i)
            i += 1
        used.add(slug)
        if level in ("2", "3"):
            outline.append((int(level), plain, slug))
        return '<h{0} id="{1}"{2}>{3}</h{0}>'.format(level, slug, attrs, text)

    body = re.sub(r"<h([1-6])([^>]*)>(.*?)</h\1>", repl, body, flags=re.S)
    return body, outline


def strip_tags(html_text):
    """去除 HTML 标签与 script/style 内容，返回折叠空白后的纯文本。"""
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html_text, flags=re.S)
    text = TAG_RE.sub(" ", text)
    return html.unescape(re.sub(r"\s+", " ", text)).strip()


def extract_sections(body):
    """按 h2 分节提取纯文本，返回 (引言文本, [(锚点, 节标题, 节文本)])。"""
    heads = list(re.finditer(r"<h2([^>]*)>(.*?)</h2>", body, re.S))
    intro = strip_tags(body[:heads[0].start()]) if heads else strip_tags(body)
    sections = []
    for i, m in enumerate(heads):
        id_m = re.search(r'id="([^"]*)"', m.group(1))
        anchor = id_m.group(1) if id_m else ""
        text_end = heads[i + 1].start() if i + 1 < len(heads) else len(body)
        sections.append((anchor, strip_tags(m.group(2)), strip_tags(body[m.end():text_end])))
    return intro, sections


def render_outline(outline):
    """渲染文章页右侧本页目录。"""
    if not outline:
        return ""
    items = ['<li><a class="outline-link level-{0}" href="#{1}">{2}</a></li>'.format(level, slug, text)
             for level, text, slug in outline]
    return ('<aside class="doc-toc"><div class="outline-title">本页目录</div>'
            '<ul class="outline-menu">{0}</ul></aside>'.format("\n".join(items)))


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


def strip_first_h1(body):
    """移除正文首个 h1（标题改由页面标题区展示）。"""
    m = re.match(r"\s*<h1[^>]*>.*?</h1>", body, re.S)
    return body[m.end():] if m else body


def wrap_external_section(body):
    """为"外部专栏"标题起的尾部区块包裹容器，链接不显示下划线装饰。"""
    m = re.search(r"<h[23][^>]*>外部专栏</h[23]>", body)
    if not m:
        return body
    nxt = re.search(r"<h[23][^>]*>", body[m.end():])
    end = m.end() + nxt.start() if nxt else len(body)
    return body[:m.start()] + '<div class="ext-section">' + body[m.start():end] + "</div>" + body[end:]


def split_first_ol(body):
    """拆出正文中首个有序列表，返回 (前段, 列表 HTML, 后段)。"""
    m = re.search(r"<ol[^>]*>.*?</ol>", body, re.S)
    if not m:
        return body, None, ""
    return body[:m.start()], m.group(0), body[m.end():]


def render_pagination(page_no, total, first_out_path):
    """渲染分页导航（链接指向同目录的 README[-N].html）。"""
    base = os.path.splitext(first_out_path)[0]

    def page_href(n):
        return os.path.basename(base + ("" if n == 1 else "-{0}".format(n)) + ".html")

    parts = []
    if page_no > 1:
        parts.append('<a href="{0}">&lsaquo; 上一页</a>'.format(page_href(page_no - 1)))
    for n in range(1, total + 1):
        if n == page_no:
            parts.append('<span class="page-current">{0}</span>'.format(n))
        else:
            parts.append('<a href="{0}">{1}</a>'.format(page_href(n), n))
    if page_no < total:
        parts.append('<a href="{0}">下一页 &rsaquo;</a>'.format(page_href(page_no + 1)))
    return '<nav class="pagination">{0}</nav>'.format("\n".join(parts))


def render_page(title, prefix, body, pygments_css="", home_active=False, body_class=""):
    return PAGE_TEMPLATE.substitute(
        title=title,
        body_class=body_class,
        assets_prefix=prefix + "assets/",
        index_href=prefix + "index.html",
        home_active=" active" if home_active else "",
        site_css=SITE_CSS.substitute(),
        pygments_css=pygments_css,
        theme_init=THEME_INIT_SCRIPT,
        theme_toggle=THEME_TOGGLE_SCRIPT,
        site_script=SITE_SCRIPT.substitute(
            base=prefix,
            copy_icon=COPY_ICON,
            copy_ok_icon=COPY_OK_ICON,
        ),
        mermaid_script=MERMAID_SCRIPT,
        icon_sun=SUN_ICON,
        icon_moon=MOON_ICON,
        search_icon=SEARCH_ICON,
        github_icon=GITHUB_ICON,
        blog_url=BLOG_URL,
        repo_url=REPO_URL,
        gitee_url=GITEE_URL,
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
             '数据技术、基础设施与运维、软件工程与架构等方向。</p>',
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
    """目录 README.md → 索引页（Sidebar + 文章列表，超出 PAGE_SIZE 分页）。

    返回分页产生的全部页面索引信息。
    """
    with open(md_path, "r", encoding="utf-8") as f:
        md_text = f.read()
    body = rewrite_md_links(convert_md_to_html(md_text))
    body, _ = add_heading_ids(body)
    body = wrap_code_blocks(body, fence_langs(md_text))
    body = wrap_external_section(body)
    prefix = "../" if os.path.dirname(out_path) != OUTPUT_DIR else ""
    active_dir = os.path.relpath(out_path, OUTPUT_DIR).replace("\\", "/").split("/")[0]
    pygments_css = build_dark_pygments_css()
    sidebar = render_sidebar(prefix, active_dir)
    title = CATEGORY_MAP[active_dir][1] if active_dir in CATEGORY_MAP \
        else os.path.splitext(os.path.basename(md_path))[0]

    # 拆出文章列表（首个有序列表），按 PAGE_SIZE 重组为多页
    head, ol_html, tail = split_first_ol(body)
    pages = []
    if ol_html:
        items = re.findall(r"<li>.*?</li>", ol_html, re.S)
        for start in range(0, len(items), PAGE_SIZE):
            chunk = "".join(re.sub(r"<a ", '<a target="_blank" ', li, count=1)
                            for li in items[start:start + PAGE_SIZE])
            ol = '<ol style="counter-reset: article {0}">{1}</ol>'.format(start, chunk)
            pages.append(head + ol + tail)
    else:
        pages = [body]

    total = len(pages)
    infos = []
    for idx, content in enumerate(pages):
        page_no = idx + 1
        out = out_path if page_no == 1 else os.path.splitext(out_path)[0] + "-{0}.html".format(page_no)
        rel_page = os.path.relpath(out, OUTPUT_DIR).replace("\\", "/")
        if total > 1:
            content += render_pagination(page_no, total, out_path)
        page_body = '<div class="page-layout">\n{0}\n<article class="article-card">' \
                    '<div class="article-body">{1}</div></article>\n</div>'.format(sidebar, content)
        page_title = title if total == 1 else "{0}（{1}/{2}）".format(title, page_no, total)
        html_doc = render_page(page_title, prefix, page_body, pygments_css=pygments_css)
        with open(out, "w", encoding="utf-8") as f:
            f.write(html_doc)
        infos.append({"t": page_title, "p": rel_page, "intro": strip_tags(content), "sections": []})
    return infos


def render_article_page(md_path, out_path):
    """文章 md → 文章页（正文 + 本页目录相连的白底布局，无分类侧栏）。"""
    with open(md_path, "r", encoding="utf-8") as f:
        md_text = f.read()
    title = os.path.splitext(os.path.basename(md_path))[0]
    body = rewrite_md_links(convert_md_to_html(md_text))
    body, outline = add_heading_ids(body)
    body = strip_first_h1(body)
    body = wrap_code_blocks(body, fence_langs(md_text))
    prefix = "../" if os.path.dirname(out_path) != OUTPUT_DIR else ""
    display_title = re.sub(r"^\d+-", "", title)
    page_body = '<div class="doc-layout">' \
                '<article class="doc-body article-body">' \
                '<h1 class="doc-title">{0}</h1>{1}</article>{2}</div>'.format(
                    display_title, body, render_outline(outline))
    html_doc = render_page(title, prefix, page_body, pygments_css=build_dark_pygments_css(),
                           body_class="page-doc")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html_doc)
    intro, sections = extract_sections(body)
    return {"t": title,
            "p": os.path.relpath(out_path, OUTPUT_DIR).replace("\\", "/"),
            "intro": intro, "sections": sections}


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
            # 站点 HTML 与 Markdown 源均不复制：HTML 全部由构建生成
            if name.lower().endswith((".md", ".html")) or name in EXCLUDE_FILES:
                continue
            src = os.path.join(dirpath, name)
            dst = os.path.join(OUTPUT_DIR, os.path.relpath(src, ROOT))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)


def build():
    global ARTICLE_COUNTS
    ARTICLE_COUNTS = count_articles()

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    md_files = iter_md_files()
    print("共 {0} 个 Markdown 文件待处理。".format(len(md_files)))
    success = 0
    failed = []
    search_docs = []
    for md_path in md_files:
        rel = os.path.relpath(md_path, ROOT)
        try:
            out_path = output_path_for(md_path)
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            if os.path.basename(md_path) == "README.md" and os.path.dirname(md_path) != ROOT:
                # 目录 README → 索引页（可分页）
                search_docs.extend(render_readme_page(md_path, out_path))
            else:
                # 其他文章 → 文章页
                search_docs.append(render_article_page(md_path, out_path))
            success += 1
        except Exception as e:  # noqa: BLE001
            print("  [FAIL] {0} -> {1}".format(rel, e))
            failed.append(rel)

    # 首页
    index_path = os.path.join(OUTPUT_DIR, "index.html")
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(render_page("Hello Wiki", "", render_home(), home_active=True))
    print("  [OK] index.html")

    # 全文搜索索引（引言与各 h2 节独立条目；以 script 方式加载，file:// 与线上均可）
    entries = []
    for info in search_docs:
        entries.append({"t": info["t"], "s": "", "p": info["p"], "a": "", "x": info["intro"]})
        for anchor, sec_title, text in info["sections"]:
            entries.append({"t": info["t"], "s": sec_title, "p": info["p"], "a": anchor, "x": text})
    with open(os.path.join(OUTPUT_DIR, "search-index.js"), "w", encoding="utf-8") as f:
        f.write("window.__SEARCH_INDEX = ")
        json.dump(entries, f, ensure_ascii=False)
        f.write(";")
    print("  [OK] search-index.js（{0} 条）".format(len(entries)))

    copy_assets()
    with open(os.path.join(OUTPUT_DIR, ".nojekyll"), "w", encoding="utf-8") as f:
        f.write("")

    print("\n构建完成：成功 {0} 个，失败 {1} 个，输出目录 _site。".format(success, len(failed)))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(build())
