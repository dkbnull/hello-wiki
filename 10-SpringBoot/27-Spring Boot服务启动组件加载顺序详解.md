# Spring Boot服务启动组件加载顺序详解

> Spring Boot 启动看似只有一行 `SpringApplication.run()`，背后却串联了配置加载、容器刷新、自动配置、Bean 实例化、Web 容器启动、Runner 执行等环节。`@PostConstruct`、`InitializingBean`、`ApplicationRunner`、`Filter` 这些扩展点谁先谁后，直接决定初始化代码能否正确工作。本文基于 Spring Boot 3.x 源码执行顺序，梳理服务启动时各组件的加载时序。

---

## 一、启动全景图

```
java -jar app.jar
    │
    ▼
┌──────────────────────────────────────────────────────┐
│ new SpringApplication()            【准备阶段】        │
│   ├── 推断应用类型（SERVLET / REACTIVE / NONE）        │
│   ├── 加载 Initializer / Listener                     │
│   └── 推断主类                                         │
└──────────────────────────────────────────────────────┘
    │
    ▼
┌──────────────────────────────────────────────────────┐
│ SpringApplication.run()            【启动阶段】        │
│   1. 发布 ApplicationStartingEvent                    │
│   2. 准备 Environment（加载配置文件）                  │
│      └── ApplicationEnvironmentPreparedEvent          │
│   3. 打印 Banner                                      │
│   4. 创建 ApplicationContext + Initializer 执行       │
│   5. 注册主类 BeanDefinition                          │
│   6. refresh()                     【核心阶段】        │
│      ├── 自动配置生效                                  │
│      ├── 创建 WebServer（Tomcat）                      │
│      ├── 批量实例化所有非懒加载单例 Bean               │
│      └── 启动 WebServer、发布 ContextRefreshedEvent   │
│   7. 发布 ApplicationStartedEvent                      │
│   8. 执行 ApplicationRunner / CommandLineRunner       │
│   9. 发布 ApplicationReadyEvent                        │
└──────────────────────────────────────────────────────┘
    │
    ▼
服务就绪，开始对外提供服务
```

> **关键认知**：进入 `refresh()` 之前，容器中只有主类一个 Bean 定义，所有业务 Bean 都在 `refresh()` 内部被定义和实例化。

---

## 二、启动前期：环境与上下文准备

### 2.1 配置文件加载优先级

环境准备阶段触发 `ApplicationEnvironmentPreparedEvent`，此时加载所有配置源。同一配置项的优先级**从低到高**：

| 优先级 | 配置来源 |
|-------|---------|
| 1（最低） | jar 包内 `application.properties` / `application.yml` |
| 2 | jar 包外 `application.properties` / `application.yml` |
| 3 | jar 包内 `application-{profile}.properties` / `yml` |
| 4 | jar 包外 `application-{profile}.properties` / `yml` |
| 5（最高） | 命令行参数 `--server.port=9090` |

规律：**外部覆盖内部、yml 覆盖 properties、带 profile 的覆盖不带的、命令行覆盖一切**。

> **注意**：此阶段容器尚未创建，监听早期事件（Starting / EnvironmentPrepared）的监听器必须通过 `spring.factories` 注册，不能注册为 `@Component`。

### 2.2 上下文创建与准备

```
1. 按应用类型创建 ApplicationContext
     SERVLET  → AnnotationConfigServletWebServerApplicationContext
2. 执行所有 ApplicationContextInitializer
     发布 ApplicationContextInitializedEvent
3. 将主类注册为 BeanDefinition（尚未实例化任何 Bean）
4. 发布 ApplicationPreparedEvent
```

---

## 三、核心阶段：refresh()

### 3.1 关键步骤

`AbstractApplicationContext.refresh()` 共十二步，标注★的是理解启动顺序的关键：

```
1.  prepareRefresh()                        初始化属性、监听器容器
2.  obtainFreshBeanFactory()                创建 BeanFactory、加载 BeanDefinition
3.  prepareBeanFactory()                    注册 Aware 处理器等基础设施
4.  postProcessBeanFactory()                留给子类扩展
5.  invokeBeanFactoryPostProcessors()   ★  自动配置在此生效
6.  registerBeanPostProcessors()            注册 BeanPostProcessor
7.  initMessageSource()                     国际化
8.  initApplicationEventMulticaster()       事件广播器
9.  onRefresh()                         ★  创建 WebServer（未启动）
10. registerListeners()                      注册事件监听器
11. finishBeanFactoryInitialization()   ★  批量实例化所有非懒加载单例 Bean
12. finishRefresh()                     ★  启动 WebServer、发布 ContextRefreshedEvent
```

### 3.2 自动配置生效时机（第 5 步）

`ConfigurationClassPostProcessor` 解析主类 `@SpringBootApplication`：

```
@ComponentScan  → 扫描业务组件（@Component/@Service/@Controller...）
@Import(AutoConfigurationImportSelector.class)
    └── 读取 AutoConfiguration.imports 中全部自动配置类
        按 @ConditionalOnClass 等条件过滤，转化为 BeanDefinition
```

**BeanFactoryPostProcessor 先于所有业务 Bean 执行**，因此可以在此时修改 BeanDefinition（如占位符解析、动态注册 Bean）。

### 3.3 WebServer 的创建与启动（第 9、12 步）

```
第 9 步 onRefresh()
    └── createWebServer()
          ├── 获取 ServletWebServerFactory（默认 Tomcat）
          │     期间执行所有 WebServerFactoryCustomizer（server.port 等生效）
          ├── 注册 Servlet / Filter / Listener
          └── 创建 WebServer（尚未监听端口）

第 12 步 finishRefresh()
    ├── 启动所有 SmartLifecycle → WebServer.start()（端口开始监听）
    ├── 发布 WebServerInitializedEvent
    └── 发布 ContextRefreshedEvent
```

由此得到一组固定顺序：

```
所有单例 Bean 初始化完毕
    → SmartInitializingSingleton
    → WebServer 启动（Tomcat started on port 8080）
    → ContextRefreshedEvent
```

> **注意**：`ContextRefreshedEvent` 之后 `run()` 尚未返回，Runner 还没执行。"所有 Bean 就绪后统一初始化"的逻辑放 `ContextRefreshedEvent` 中时机偏晚且父子容器会多次发布，首选 `SmartInitializingSingleton`。

---

## 四、单例 Bean 的初始化顺序

### 4.1 Bean 生命周期时序

```
1. 实例化                     构造方法
2. 依赖注入                   @Autowired / 构造注入完成
3. Aware 回调                 BeanNameAware → BeanFactoryAware
                              EnvironmentAware / ApplicationContextAware
4. 初始化回调                 @PostConstruct
                              → InitializingBean.afterPropertiesSet()
                              → init-method
5. BeanPostProcessor 后置     AOP 代理在此创建
```

固定口诀：**构造 → 注入 → Aware → @PostConstruct → afterPropertiesSet → init-method → AOP 代理**。

### 4.2 三种初始化回调对比

| 回调方式 | 执行顺序 | 特点 |
|---------|---------|------|
| `@PostConstruct` | **最先** | JSR-250 标准，推荐使用 |
| `InitializingBean.afterPropertiesSet()` | 居中 | 侵入性强，业务代码不推荐直接实现 |
| `init-method` | 最后 | 与 Spring API 解耦，适合第三方类适配 |

要点：

1. Aware 回调全部发生在 `@PostConstruct` 之前，因此 `@PostConstruct` 中可放心使用 `Environment`、`ApplicationContext`
2. AOP 代理在**所有初始化回调之后**创建，`@PostConstruct` 中通过 `this` 调用切面不生效（自调用问题）
3. `@PostConstruct` 只保证**自身依赖**注入完成，跨 Bean 的初始化顺序不可控，应使用 `SmartInitializingSingleton` 或 `@DependsOn`

### 4.3 SmartInitializingSingleton：容器级回调

与 Bean 级回调不同，`SmartInitializingSingleton` 的触发条件是**所有单例都已实例化**，且在 WebServer 启动之前：

```java
@Component
public class CacheWarmer implements SmartInitializingSingleton {

    @Override
    public void afterSingletonsInstantiated() {
        // 所有单例 Bean 均已就绪，可安全做批量初始化（如缓存预热）
    }
}
```

---

## 五、Web 层组件加载

### 5.1 Servlet / Filter / Listener 注册

Spring Boot 不使用 `web.xml`，Web 组件通过 `ServletContextInitializer` 统一收集注册：

| 注册方式 | 说明 |
|---------|------|
| `FilterRegistrationBean` / `ServletRegistrationBean` | 推荐方式，可设置顺序和 URL 模式 |
| 直接声明 `Filter` / `Servlet` Bean | 自动包装为对应 RegistrationBean |
| `@WebFilter` / `@WebServlet` / `@WebListener` | 需要 `@ServletComponentScan` 开启 |

多个 Filter 按 `@Order` / `Ordered` 值升序组成 FilterChain，**值越小越靠前**：

1. 未指定 `@Order` 时默认排在最后
2. Spring Security 过滤器链默认 order 为 `-100`，排在几乎所有业务 Filter 之前
3. 执行模式为洋葱模型：请求阶段正序穿过，响应阶段逆序返回

### 5.2 DispatcherServlet 初始化

`DispatcherServlet` 默认在容器启动阶段完成初始化，而非首次请求时：

```
Tomcat.start()
    └── DispatcherServlet.init()
          └── initStrategies()   ← 九大组件加载
                ├── initHandlerMappings()            处理器映射
                ├── initHandlerAdapters()            处理器适配器
                ├── initHandlerExceptionResolvers()  异常解析器
                ├── initViewResolvers()              视图解析器
                └── 其余：Multipart / Locale / Theme /
                    RequestToViewNameTranslator / FlashMapManager
```

至此请求处理链路（Filter → DispatcherServlet → Interceptor → Controller）全部就绪。

---

## 六、启动收尾：Runner 与就绪

```java
@Component
@Order(1)
public class DataInitRunner implements ApplicationRunner {

    @Override
    public void run(ApplicationArguments args) {
        // 端口已监听、所有 Bean 已就绪
        // 适合：数据预热、上报注册中心、拉取远程配置
    }
}
```

要点：

1. 所有 Runner 按 `@Order` 排序执行；`ApplicationRunner` 接收解析后的参数，推荐优先于 `CommandLineRunner`
2. 任一 Runner 抛出异常会导致应用启动失败，敏感逻辑应内部捕获
3. Runner 执行完之前端口已可接收请求，但就绪探针未通过；耗时初始化建议异步化

---

## 七、完整时序总览

### 7.1 全流程时序图

```
main()
  ├── new SpringApplication()
  │     └── 加载 Initializer / Listener
  ├── run()
  │     ├── ① ApplicationStartingEvent
  │     ├── ② Environment 准备
  │     │     └── ApplicationEnvironmentPreparedEvent
  │     │         （配置文件加载、日志系统初始化）
  │     ├── ③ Banner
  │     ├── ④ ApplicationContext 创建
  │     │     ├── Initializer 执行
  │     │     └── ApplicationContextInitializedEvent
  │     ├── ⑤ 上下文准备
  │     │     ├── 注册主类 BeanDefinition
  │     │     └── ApplicationPreparedEvent
  │     ├── ⑥ refresh()
  │     │     ├── BeanFactoryPostProcessor（自动配置生效）
  │     │     ├── BeanPostProcessor 注册
  │     │     ├── onRefresh()：创建 WebServer（未启动）
  │     │     ├── 批量实例化单例 Bean
  │     │     │     └── 每个 Bean：构造 → 注入 → Aware
  │     │     │                      → @PostConstruct
  │     │     │                      → afterPropertiesSet → init-method
  │     │     │                      → AOP 代理
  │     │     ├── SmartInitializingSingleton 回调
  │     │     ├── WebServer.start()（端口监听）
  │     │     ├── WebServerInitializedEvent
  │     │     └── ContextRefreshedEvent
  │     ├── ⑦ ApplicationStartedEvent
  │     ├── ⑧ ApplicationRunner / CommandLineRunner（按 @Order）
  │     └── ⑨ ApplicationReadyEvent
  └── main() 返回，服务常驻
```

### 7.2 扩展点时序速查表

| 顺序 | 扩展点 | 适用场景 |
|------|-------|---------|
| 1 | `EnvironmentPostProcessor` | 加密配置解密、追加配置源 |
| 2 | `ApplicationContextInitializer` | 极早期介入（需注册 spring.factories） |
| 3 | `BeanFactoryPostProcessor` | 修改 BeanDefinition、动态注册 Bean |
| 4 | Bean 生命周期回调（Aware → @PostConstruct → init） | 单个 Bean 自身初始化 |
| 5 | `SmartInitializingSingleton` | 所有 Bean 就绪后的批量初始化 |
| 6 | `ApplicationListener`（ContextRefreshedEvent 等） | 容器刷新完成 |
| 7 | `ApplicationListener`（ApplicationStartedEvent） | 存活上报 |
| 8 | `ApplicationRunner` / `CommandLineRunner` | 启动后业务初始化（首选） |
| 9 | `ApplicationListener`（ApplicationReadyEvent） | 就绪上报 |

> **口诀**：Environment 先于容器，容器先于 Bean，Bean 先于 WebServer，WebServer 先于 Runner。

---

## 八、常见误区

| 误区 | 正解 |
|------|------|
| 在 `@PostConstruct` 中调用其他 Bean 的方法一定安全 | ❌ 只保证自身依赖注入完成，跨 Bean 顺序不可控，应用 `SmartInitializingSingleton` 或 `@DependsOn` |
| 在 `ContextRefreshedEvent` 中做"启动后"逻辑 | ⚠️ 此时 Runner 尚未执行，且可能多次发布，应放在 Runner |
| `@Order` 能控制 Bean 实例化顺序 | ❌ 只控制集合注入、Filter、Runner 等的排序，实例化先后由依赖关系决定 |
| `@Lazy` 的 Bean 也会在启动时初始化 | ❌ 首次被使用时才初始化；开启 `spring.main.lazy-initialization=true` 后所有 Bean 均延迟 |
| Runner 异常会被吞掉 | ❌ 会导致启动失败、应用退出 |
| 所有初始化回调都在端口监听之前完成 | ❌ Bean 初始化在端口监听之前，Runner 在端口监听**之后** |

---

## 九、Spring Boot 2.x 与 3.x 的差异

启动顺序本身在 2.x 与 3.x 中完全一致，差别集中在注册方式与依赖环境：

| 差别点 | Spring Boot 2.x | Spring Boot 3.x |
|-------|----------------|-----------------|
| 自动配置注册文件 | `META-INF/spring.factories`（`EnableAutoConfiguration` key） | `META-INF/spring/org.springframework.boot.autoconfigure.AutoConfiguration.imports` |
| 自动配置注解 | `@Configuration` | `@AutoConfiguration`（支持 `before/after` 排序） |
| Servlet 包命名空间 | `javax.servlet.*`（Tomcat 9） | `jakarta.servlet.*`（Tomcat 10.1） |
| Java 基线 | Java 8+ | Java 17+ |
| Spring Framework | 5.x | 6.x |
| `spring.factories` 其他扩展点 | Listener / Initializer / EnvironmentPostProcessor | 不变，仍从 `spring.factories` 加载 |

注意：新注册文件自 2.7 开始支持，3.x 起移除了从 `spring.factories` 读取自动配置的兼容逻辑。自定义 Starter 从 2.x 迁移到 3.x 时，仅需将自动配置类迁移到新文件并改用 `@AutoConfiguration` 注解；`Filter` / `Servlet` 等代码的 `javax` 导入需改为 `jakarta`。

---

## 十一、参考文档

- [Spring Boot - SpringApplication](https://docs.spring.io/spring-boot/reference/features/spring-application.html)
- [Spring Boot - Externalized Configuration](https://docs.spring.io/spring-boot/reference/features/external-config.html)
- [Spring Framework - Bean Lifecycle](https://docs.spring.io/spring-framework/reference/core/beans/factory-nature.html)
- [Spring Framework - Servlet Filters](https://docs.spring.io/spring-framework/reference/web/webmvc/filters.html)

---

<p align="center">
    <a href="https://github.com/dkbnull/hello-wiki/blob/main/10-SpringBoot/27-Spring%20Boot%E6%9C%8D%E5%8A%A1%E5%90%AF%E5%8A%A8%E7%BB%84%E4%BB%B6%E5%8A%A0%E8%BD%BD%E9%A1%BA%E5%BA%8F%E8%AF%A6%E8%A7%A3.md" target="_blank">
        <img src="https://img.shields.io/badge/GitHub-访问地址-blue?logo=github">
    </a>
    <a href="https://gitee.com/dkbnull/hello-wiki/blob/main/10-SpringBoot/27-Spring%20Boot%E6%9C%8D%E5%8A%A1%E5%90%AF%E5%8A%A8%E7%BB%84%E4%BB%B6%E5%8A%A0%E8%BD%BD%E9%A1%BA%E5%BA%8F%E8%AF%A6%E8%A7%A3.md" target="_blank">
        <img src="https://img.shields.io/badge/Gitee-访问地址-red?logo=gitee">
    </a>
    <a href="https://mp.weixin.qq.com/s/L2WzuBdGT2GfGwgwxbPuOQ" target="_blank">
       <img src="https://img.shields.io/badge/微信公众号-访问地址-brightgreen?logo=wechat">
    </a>
    <a href="https://blog.csdn.net/dkbnull/article/details/172792954" target="_blank">
       <img src="https://img.shields.io/badge/CSDN-访问地址-red?logo=csdn">
    </a>
    <a href="https://juejin.cn/post/7721021230731771954" target="_blank">
       <img src="https://img.shields.io/badge/掘金-访问地址-blue?logo=juejin">
    </a>
    <a href="https://zhuanlan.zhihu.com/p/2118064711690461935" target="_blank">
       <img src="https://img.shields.io/badge/知乎-访问地址-blue?logo=zhihu">
    </a>    
</p>

