# 🏠 房屋出租管理

单文件 Streamlit 应用 + Supabase 数据库，全部文件在 `D:\666\house`。

## 一、建表（一次性，2 分钟）

1. 打开 https://supabase.com/dashboard → 选项目 `cikdvnuigdmvlyziatfs`
2. 左侧 **SQL Editor** → **New query**
3. 把 `schema.sql` 的内容整段粘贴进去 → 点 **Run**
4. 看到 Success 即可（会在 `public` 下建 5 张表）

## 二、本地运行

```powershell
cd D:\666\house
pip install -r requirements.txt
streamlit run app.py
```

浏览器打开 http://localhost:8501 ，输入管理密码（默认 `888888`，在
`.streamlit\secrets.toml` 里改）。

## 三、配置

`.streamlit\secrets.toml`：

```toml
SUPABASE_URL = "https://cikdvnuigdmvlyziatfs.supabase.co"
SUPABASE_KEY = "sb_publishable_fBxxLpYOBD0GeQ6V6ef6Lw_V-upGzn_"
ADMIN_PASS   = "888888"
```

> `SUPABASE_KEY` 用的是项目的 **publishable key**（等价旧的 anon key），
> 只能读写这张项目里的数据；不要换成 service_role key（那是全权限，别外传）。

## 四、注册一个公网网址（免费）

### 1) 先把代码放上 GitHub

1. 打开 https://github.com/new → Repository name 填 `house` → Private → Create
2. 在 `D:\666\house` 里执行：

```powershell
git init
git add .
git commit -m "house init"
git branch -M main
git remote add origin https://github.com/你的用户名/house.git
git push -u origin main
```

> `.streamlit/secrets.toml` 不建议上传（含密码）；上传也行，但更稳妥的是
> 在 Streamlit Cloud 的后台单独填 secrets。要排除就建 `.gitignore` 写一行
> `.streamlit/secrets.toml`。

### 2) 在 Streamlit Cloud 创建应用

1. 打开 https://share.streamlit.io → 用 GitHub 账号登录
2. 点 **New app**
3. 填写：
   - Repository：`你的用户名/house`
   - Branch：`main`
   - Main file path：`app.py`
4. 点 **Advanced settings → Secrets**，粘贴：

```toml
SUPABASE_URL = "https://cikdvnuigdmvlyziatfs.supabase.co"
SUPABASE_KEY = "sb_publishable_fBxxLpYOBD0GeQ6V6ef6Lw_V-upGzn_"
ADMIN_PASS   = "888888"
```

5. 点 **Deploy**，等 1~3 分钟

### 3) 你会得到的网址

形如：

```
https://你的应用名.streamlit.app
```

这就是"主页面网址"。可以直接发给别人；手机浏览器也能用，可"添加到主屏幕"。

### 4) 以后改代码

改完 `D:\666\house` 里的文件后：

```powershell
git add .
git commit -m "update"
git push
```

Streamlit Cloud 会自动重新部署（约 1 分钟）。

## 五、功能

| 页面 | 说明 |
|---|---|
| 📊 概览 | 房间数、已租、出租率、当月净收入、近 12 月租金图、欠费提醒 |
| 🏠 房源 | 房间名称/面积/月租/状态/地址，增删 |
| 👤 租客 | 姓名/电话/证件/备注 |
| 📄 合同 | 房间+租客+起止+月租+押金，签合同自动把房间置为已租 |
| 💰 收租台账 | 按月份一键生成应收，登记已收，未收提醒 |
| 🧾 支出 | 水电/维修/物业等按月登记 |
| ⚙️ 数据 | 每张表导出 CSV 备份 |

## 六、注意

- 这是**单管理密码**的简单系统，适合你自己用；如果要多人分角色，需要再加
  用户表与权限（可参照财务系统的做法）。
- 数据在 Supabase，免费额度足够小规模使用；建议每月导出一次 CSV 备份。
