// 分类数据：sidebar、面包屑、首页共享（浏览器安全，无 Node 依赖）

export const CATEGORY_NAMES: Record<string, string> = {
  '01-Java': 'Java',
  '02-Python': 'Python',
  '03-Dart': 'Dart',
  '10-SpringBoot': 'Spring Boot',
  '11-SpringCloud': 'Spring Cloud',
  '20-Vue': 'Vue',
  '30-Android': 'Android',
  '40-Database': 'Database',
  '41-Redis': 'Redis',
  '50-Linux': 'Linux',
  '51-Docker': 'Docker',
  '99-Misc': 'Misc',
}

// 首页展示顺序的分组结构
export const GROUPS: { text: string; dirs: string[] }[] = [
  { text: '编程语言', dirs: ['01-Java', '02-Python', '03-Dart'] },
  { text: '后端开发', dirs: ['10-SpringBoot', '11-SpringCloud'] },
  { text: '前端开发', dirs: ['20-Vue'] },
  { text: '移动端开发', dirs: ['30-Android'] },
  { text: '数据技术', dirs: ['40-Database', '41-Redis'] },
  { text: '基础设施与运维', dirs: ['50-Linux', '51-Docker'] },
  { text: '杂项', dirs: ['99-Misc'] },
]

// 文件名去掉数字序号前缀作为展示标题
export function articleTitle(file: string): string {
  return file.replace(/\.md$/, '').replace(/^\d+-/, '')
}
