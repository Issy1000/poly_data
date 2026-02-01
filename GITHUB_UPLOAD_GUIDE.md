# GitHub上传指南

## 当前状态 ✅

已完成：
- ✅ 创建 `.gitignore`（保护敏感信息）
- ✅ 创建 `README.md`（项目说明）
- ✅ 添加45个项目文件
- ✅ 创建提交（7,472行代码）

待完成：
- ⏳ 配置GitHub认证
- ⏳ 推送到远程仓库

## 快速上传方式

### 方式A：使用Personal Access Token（推荐）

#### 步骤1：生成Token

1. 打开浏览器访问: https://github.com/settings/tokens
2. 点击 **"Generate new token"** → **"Generate new token (classic)"**
3. 配置:
   ```
   Note: Polymarket Bot Upload
   Expiration: 90 days
   勾选: ✅ repo (Full control of private repositories)
   ```
4. 点击 **"Generate token"**
5. **立即复制token**（只显示一次！）

#### 步骤2：配置并推送

打开PowerShell，运行：

```bash
# 进入项目目录
cd c:\Users\Issy\issy\poly_data

# 配置远程仓库（替换YOUR_TOKEN为你的token）
git remote set-url origin https://YOUR_TOKEN@github.com/warproxxx/poly_data.git

# 推送到GitHub
git push origin main
```

**成功！** 访问 https://github.com/warproxxx/poly_data 查看

---

### 方式B：创建新仓库（如果warproxxx不是你的）

#### 步骤1：在GitHub创建新仓库

1. 访问: https://github.com/new
2. 填写:
   ```
   Repository name: polymarket-weather-bot
   Description: Polymarket Weather Arbitrage Trading Bot
   Visibility: Public 或 Private
   ⚠️ 不要勾选 "Initialize with README"
   ```
3. 点击 **"Create repository"**

#### 步骤2：关联并推送

```bash
# 修改远程仓库地址（替换YOUR_USERNAME）
git remote set-url origin https://github.com/YOUR_USERNAME/polymarket-weather-bot.git

# 生成token（参考方式A步骤1）

# 配置使用token
git remote set-url origin https://YOUR_TOKEN@github.com/YOUR_USERNAME/polymarket-weather-bot.git

# 推送
git push -u origin main
```

---

## 验证上传

推送成功后，你应该能在GitHub上看到：

### 📁 文件结构
```
poly_data/
├── README.md                    ← 项目主页
├── .gitignore                   ← 保护敏感信息
├── requirements_bot.txt         ← Python依赖
├── bot_config.json              ← Bot配置
├── polymarket_trading_bot.py    ← 主程序
└── ... (45个文件)
```

### 📊 仓库统计
- Commits: 1+ 
- Files: 45+
- Lines: 7,472+
- Language: Python

### 📱 README展示
- 项目介绍
- 快速开始
- 性能数据
- 配置说明

---

## 后续更新

当你修改代码后，更新GitHub：

```bash
# 查看修改
git status

# 添加修改的文件
git add .

# 创建提交
git commit -m "你的更新说明"

# 推送到GitHub
git push origin main
```

---

## 常见问题

### Q: Token忘记了怎么办？
**A:** Token只显示一次，忘记了需要重新生成。之前的token会自动失效。

### Q: 推送时要求输入用户名密码？
**A:** GitHub已废除密码认证，必须使用Personal Access Token。

### Q: 如何更新token？
**A:** 
```bash
git remote set-url origin https://NEW_TOKEN@github.com/username/repo.git
```

### Q: 如何查看当前远程地址？
**A:**
```bash
git remote -v
```

### Q: 误提交了敏感信息怎么办？
**A:** 
1. 立即修改`.gitignore`
2. `git rm --cached 敏感文件`
3. `git commit -m "Remove sensitive files"`
4. `git push origin main --force`
5. 更换泄露的密钥/token

### Q: 文件太大无法推送？
**A:** GitHub单文件限制100MB，仓库建议<1GB。
- 使用`.gitignore`排除大文件
- 或使用Git LFS: https://git-lfs.github.com/

---

## 安全提示

### ✅ 已保护的内容（.gitignore）
- `.env` 文件（API密钥）
- 大数据文件（50GB+ CSV）
- 交易历史（个人信息）
- Python缓存
- IDE配置

### ⚠️ 检查清单
推送前确认：
- [ ] `.env`文件没有被添加
- [ ] 没有私钥或密码在代码中
- [ ] 没有个人交易记录
- [ ] README.md没有敏感信息

### 🔒 最佳实践
1. 定期检查`.gitignore`
2. 使用`.env.example`代替真实`.env`
3. Token设置过期时间
4. 不要在公共仓库放敏感代码
5. 使用GitHub Secrets存储密钥

---

## 需要帮助？

- GitHub文档: https://docs.github.com
- Git文档: https://git-scm.com/doc
- 问题反馈: GitHub Issues

---

**准备好了吗？**

1. 生成GitHub Token: https://github.com/settings/tokens
2. 运行命令推送到GitHub
3. 访问你的仓库查看结果！

祝顺利！🚀
