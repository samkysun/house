# 🏠 房屋出租管理

独立系统（与其它项目无关）。Streamlit + Supabase。

## 一、建表（一次性）

Supabase → 项目 `cikdvnuigdmvlyziatfs` → SQL Editor → 粘贴 `schema.sql` → Run

会建 6 张表：房间、租客、合同、收租、支出、用户。

## 二、登录 / 注册

- 打开应用后先点「注册」，**第一个注册的账号自动成为管理员**；
- 之后的人注册就是普通用户；
- 侧边栏「修改密码」可随时改自己的密码；
- 管理员在「👥 用户」页可以重置别人密码、停用账号。

## 三、功能

概览（出租率/月收入/欠费）、房源、租客、合同、收租台账（一键生成应收、
标记已收）、支出、数据导出、用户管理（管理员）。

## 四、Secrets（Streamlit 后台）

```toml
SUPABASE_URL = "https://cikdvnuigdmvlyziatfs.supabase.co"
SUPABASE_KEY = "sb_publishable_fBxxLpYOBD0GeQ6V6ef6Lw_V-upGzn_"
```

密码不放在 secrets 里，全部存在数据库的用户表（加盐哈希）。

## 五、云端自动备份

- 每次增删改后 60 秒内自动备份一次到 GitHub 私有仓库 `samkysun/house-backup`；
- 每天另存一份 `daily/YYYY-MM-DD.json` 快照；
- 「⚙️ 数据」页可手动「立即备份」「下载备份」「从云端备份恢复」。

需要在 Streamlit Secrets 里补两项：

```toml
BACKUP_GH_TOKEN = "GitHub 个人令牌（repo 权限）"
BACKUP_GH_REPO  = "samkysun/house-backup"
```

> 备份仓库请务必设为 **Private**（含租客电话等敏感信息）。
