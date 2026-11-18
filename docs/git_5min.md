# Git 五分钟上手（完全新手版）

> 目标：**周六之前，把代码传到 GitHub 上。**
> 下面两条路，选一条就行。**路线 B 不用装任何软件**，实在搞不定就用它。

---

## 路线 A：GitHub Desktop（推荐，像网盘）

### 第一次（只做一次）

1. 去 https://github.com 注册账号（用邮箱，**记住用户名和密码**）
2. 下载 GitHub Desktop：https://desktop.github.com
3. 安装、打开，用刚注册的账号登录
4. 菜单 `File → Clone repository`，选你们组的仓库，点 Clone
5. 选一个你找得到的文件夹（比如 `D:\github\zhiheng`），点确认

之后你电脑上就有这个文件夹了，**所有工作都在这个文件夹里做**。

### 以后每次上传（三步）

1. 改完文件，回到 GitHub Desktop
2. 左下角会列出你改了哪些文件，在 `Summary` 里写一句**你改了什么**（例：`完成接口文档`）
3. 点 **`Commit to main`** → 再点上方 **`Push origin`**

看到 `Pushed` 就成了。

---

## 路线 B：网页上传（不用装软件）

1. 浏览器打开仓库页面
2. 点 **`Add file` → `Upload files`**
3. 把你的文件/文件夹**拖进网页**
4. 下面 `Commit changes` 里写一句说明，点绿色按钮

> 缺点：每次都要重传，而且**同名文件会被覆盖**。
> 优点：零安装，五分钟能会。

**建议：C 用路线 A，A 和 B 用路线 B。** A、B 只需要上传自己目录里的几个文件，不用理解 Git。

---

## 三条铁律

### 1. 只改自己目录里的文件

| 人 | 你只能改这里 |
|---|---|
| A | `backend/app/features/text_audio/`、`frontend/src/components/text/` |
| B | `backend/app/features/vision/`、`frontend/src/components/vision/` |
| C | 其他所有地方 |

改了别人的文件，对方一推送就会冲突，会很难修。

### 2. 上传前先看左下角列出来的文件

如果列表里出现 `node_modules`、`*.index`、`*.pyc`、`.venv`，**立刻取消**，说明 `.gitignore` 没生效，去群里喊 C。

### 3. 不懂就推上去再说

推错了可以改，**不推才是问题**。周六要求的是“有代码在仓库里”。

---

## 常见报错（抄下来备用）

| 报错 | 意思 | 怎么办 |
|---|---|---|
| `Authentication failed` | 密码错 / 要用 token | 在 GitHub Desktop 里重新登录 |
| `Updates were rejected` | 别人先推了，你落后了 | 先点 `Fetch origin` → `Pull`，再 `Push` |
| `Merge conflict` | 两个人改了同一行 | **停下来，群里喊 C**，别自己瞎点 |
| 网页一直转圈打不开 | 网络问题 | 换网络 / 开代理 / 改用 Gitee |

---

## 一句话总结

**改文件 → 写一句说明 → Commit → Push。** 就这四个动作。
