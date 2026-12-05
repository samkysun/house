# -*- coding: utf-8 -*-
"""房屋出租管理系统（Streamlit + Supabase，含用户注册/登录）"""
import datetime as dt
import hashlib
import io
import os
import secrets
import uuid

import pandas as pd
import streamlit as st

st.set_page_config(page_title="房屋出租管理", page_icon="🏠", layout="wide")


def cfg(k, default=""):
    try:
        v = st.secrets.get(k, None)
        if v:
            return v
    except Exception:
        pass
    return os.environ.get(k, default)


SUPABASE_URL = cfg("SUPABASE_URL", "https://cikdvnuigdmvlyziatfs.supabase.co")
SUPABASE_KEY = cfg("SUPABASE_KEY", "")


@st.cache_resource
def sb():
    if not SUPABASE_KEY:
        return None
    from supabase import create_client
    return create_client(SUPABASE_URL, SUPABASE_KEY)


def db():
    c = sb()
    if not c:
        st.error("未配置 SUPABASE_KEY（.streamlit/secrets.toml）")
        st.stop()
    return c


def q(table, **kw):
    try:
        t = db().table(table).select("*")
        for k, v in kw.items():
            t = t.eq(k, v)
        return t.execute().data or []
    except Exception:
        return []


def put(table, row, on="id"):
    try:
        db().table(table).upsert(row, on_conflict=on).execute()
        st.session_state["_bk_dirty"] = True
        return True, ""
    except Exception as e:
        return False, str(e)[:200]


def rm(table, rid):
    try:
        db().table(table).delete().eq("id", rid).execute()
        st.session_state["_bk_dirty"] = True
        return True
    except Exception:
        return False


# ---------------- 云端自动备份（GitHub 私有仓库） ----------------
BACKUP_TOKEN = cfg("BACKUP_GH_TOKEN", "")
BACKUP_REPO = cfg("BACKUP_GH_REPO", "samkysun/house-backup")
BACKUP_BRANCH = cfg("BACKUP_GH_BRANCH", "main")
_TABLES = ["hr_users", "hr_rooms", "hr_tenants", "hr_leases",
           "hr_payments", "hr_expenses"]


def _bk_headers():
    return {"Authorization": f"Bearer {BACKUP_TOKEN}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "house-backup"}


def _bk_put(path, text, msg="house backup"):
    """把文本写到备份仓库的 path（自动新建/更新）"""
    import base64
    import json as _j
    import urllib.request
    if not BACKUP_TOKEN:
        return False, "未配置 BACKUP_GH_TOKEN"
    url = f"https://api.github.com/repos/{BACKUP_REPO}/contents/{path}"
    body = {"message": msg,
            "content": base64.b64encode(text.encode("utf-8")).decode(),
            "branch": BACKUP_BRANCH}
    try:
        rq = urllib.request.Request(f"{url}?ref={BACKUP_BRANCH}",
                                    headers=_bk_headers())
        sha = _j.loads(urllib.request.urlopen(rq, timeout=30).read().decode())["sha"]
        body["sha"] = sha
    except Exception:
        pass
    try:
        rq = urllib.request.Request(
            url, data=_j.dumps(body).encode(),
            headers={**_bk_headers(), "Content-Type": "application/json"},
            method="PUT")
        urllib.request.urlopen(rq, timeout=60)
        return True, ""
    except Exception as e:
        return False, str(e)[:160]


def _bk_get(path):
    import base64
    import json as _j
    import urllib.request
    if not BACKUP_TOKEN:
        return None
    url = f"https://api.github.com/repos/{BACKUP_REPO}/contents/{path}?ref={BACKUP_BRANCH}"
    try:
        d = _j.loads(urllib.request.urlopen(
            urllib.request.Request(url, headers=_bk_headers()),
            timeout=60).read().decode())
        return base64.b64decode(d["content"]).decode("utf-8")
    except Exception:
        return None


def backup_now():
    """把 6 张表全量备份：latest.json + 当天快照"""
    import json as _j
    data = {"time": dt.datetime.now().isoformat(timespec="seconds"), "tables": {}}
    for t in _TABLES:
        data["tables"][t] = q(t)
    txt = _j.dumps(data, ensure_ascii=False, indent=1)
    today = dt.date.today().strftime("%Y-%m-%d")
    ok1, err = _bk_put("latest.json", txt)
    _bk_put(f"daily/{today}.json", txt)
    if ok1:
        st.session_state["_bk_last"] = data["time"]
        st.session_state["_bk_dirty"] = False
    return ok1, err


def maybe_auto_backup():
    """有改动时自动备份（60 秒节流）"""
    import time as _t
    if not BACKUP_TOKEN:
        return
    if not st.session_state.get("_bk_dirty"):
        return
    now = _t.time()
    if now - st.session_state.get("_bk_ts", 0) < 60:
        return
    st.session_state["_bk_ts"] = now
    backup_now()


def uid():
    return uuid.uuid4().hex[:12]


def money(x):
    try:
        return f"{float(x):,.2f}"
    except Exception:
        return "0.00"


# ---------------- 密码 ----------------
def hash_pwd(pwd):
    salt = secrets.token_hex(8)
    h = hashlib.pbkdf2_hmac("sha256", pwd.encode(), salt.encode(), 120000).hex()
    return f"{salt}${h}"


def check_pwd(pwd, stored):
    try:
        salt, h = str(stored).split("$", 1)
    except Exception:
        return False
    return hashlib.pbkdf2_hmac("sha256", pwd.encode(), salt.encode(),
                               120000).hex() == h


def find_user(name):
    rows = q("hr_users", username=name)
    return rows[0] if rows else None


# ---------------- 未登录界面 ----------------
if "user" not in st.session_state:
    st.session_state.user = None

if not st.session_state.user:
    st.title("🏠 房屋出租管理")
    st.caption("第一次使用请先「注册」，第一个注册的账号自动成为管理员。")
    t1, t2 = st.tabs(["登录", "注册"])
    with t1:
        u = st.text_input("用户名", key="li_u")
        p = st.text_input("密码", type="password", key="li_p")
        if st.button("登录", type="primary", key="li_go"):
            row = find_user(u.strip())
            if not row:
                st.error("用户名不存在")
            elif not row.get("active", True):
                st.error("该账号已被停用")
            elif check_pwd(p, row.get("pwd", "")):
                st.session_state.user = {"username": row["username"],
                                         "role": row.get("role", "user")}
                st.rerun()
            else:
                st.error("密码不对")
    with t2:
        nu = st.text_input("新用户名", key="rg_u")
        np1 = st.text_input("密码（至少 6 位）", type="password", key="rg_p1")
        np2 = st.text_input("再输一次", type="password", key="rg_p2")
        if st.button("注册", key="rg_go"):
            nu = nu.strip()
            if len(nu) < 3:
                st.error("用户名至少 3 位")
            elif find_user(nu):
                st.error("用户名已存在")
            elif len(np1) < 6:
                st.error("密码至少 6 位")
            elif np1 != np2:
                st.error("两次密码不一致")
            else:
                role = "admin" if not q("hr_users") else "user"
                ok, err = put("hr_users", {
                    "id": uid(), "username": nu, "pwd": hash_pwd(np1),
                    "role": role, "active": True,
                    "created_at": dt.datetime.now().isoformat(timespec="seconds")})
                if ok:
                    st.success(f"注册成功（角色：{role}），请到「登录」页登录")
                else:
                    st.error(f"失败：{err}")
    st.stop()

# ---------------- 已登录 ----------------
ME = st.session_state.user
IS_ADMIN = ME["role"] == "admin"

with st.sidebar:
    st.markdown(f"**{ME['username']}**（{'管理员' if IS_ADMIN else '普通用户'}）")
    if st.button("退出登录", key="logout"):
        st.session_state.user = None
        st.rerun()
    with st.expander("🔑 修改密码"):
        o = st.text_input("原密码", type="password", key="chg_o")
        n1 = st.text_input("新密码", type="password", key="chg_n1")
        n2 = st.text_input("确认新密码", type="password", key="chg_n2")
        if st.button("保存新密码", key="chg_go"):
            row = find_user(ME["username"])
            if not check_pwd(o, row.get("pwd", "")):
                st.error("原密码不对")
            elif len(n1) < 6:
                st.error("新密码至少 6 位")
            elif n1 != n2:
                st.error("两次不一致")
            else:
                ok, err = put("hr_users", {**row, "pwd": hash_pwd(n1)})
                st.success("已修改，下次用新密码登录") if ok else st.error(err)

st.title("🏠 房屋出租管理")

tabs = st.tabs(["📊 概览", "🏠 房源", "👤 租客", "📄 合同", "💰 收租台账",
                "🧾 支出", "⚙️ 数据"] + (["👥 用户"] if IS_ADMIN else []))

rooms = q("hr_rooms")
tenants = q("hr_tenants")
leases = q("hr_leases")
pays = q("hr_payments")
exps = q("hr_expenses")

with tabs[0]:
    c1, c2, c3, c4 = st.columns(4)
    total_rooms = len(rooms)
    rented = sum(1 for r in rooms if str(r.get("status")) == "已租")
    c1.metric("房间总数", total_rooms)
    c2.metric("已租", rented)
    c3.metric("出租率", f"{(rented / total_rooms * 100 if total_rooms else 0):.0f}%")
    month = dt.date.today().strftime("%Y-%m")
    inc = sum(float(p.get("amount") or 0) for p in pays
              if str(p.get("month")) == month and str(p.get("kind")) == "租金")
    exp = sum(float(e.get("amount") or 0) for e in exps
              if str(e.get("month")) == month)
    c4.metric(f"{month} 净收入", money(inc - exp))
    st.caption(f"{month}：租金收入 {money(inc)}｜支出 {money(exp)}")
    if pays:
        df = pd.DataFrame(pays)
        df["month"] = df["month"].astype(str)
        g = df[df["kind"] == "租金"].groupby("month")["amount"].sum().tail(12)
        st.markdown("**近 12 个月租金收入**")
        st.bar_chart(g)
    due = [p for p in pays if str(p.get("status")) == "未收"]
    if due:
        st.warning(f"有 {len(due)} 笔未收租金，合计 "
                   f"{money(sum(float(p.get('amount') or 0) for p in due))}")

with tabs[1]:
    st.subheader("房源 / 房间")
    with st.form("room_form", clear_on_submit=True):
        a, b, c = st.columns(3)
        with a:
            name = st.text_input("房间名称", placeholder="如 A栋-301")
            area = st.number_input("面积(㎡)", 0.0, 1000.0, 60.0, 1.0)
        with b:
            rent = st.number_input("月租(元)", 0.0, 100000.0, 2000.0, 100.0)
            status = st.selectbox("状态", ["空置", "已租", "维修中"])
        with c:
            addr = st.text_input("地址/备注")
        if st.form_submit_button("➕ 添加房间", type="primary"):
            ok, err = put("hr_rooms", {"id": uid(), "name": name, "area": area,
                                       "rent": rent, "status": status, "addr": addr})
            st.success("已添加") if ok else st.error(f"失败：{err}")
            st.rerun()
    if rooms:
        df = pd.DataFrame(rooms)[["id", "name", "area", "rent", "status", "addr"]]
        df.columns = ["ID", "房间", "面积", "月租", "状态", "地址"]
        st.dataframe(df, use_container_width=True, hide_index=True)
        rid = st.selectbox("要删除的房间", [r["id"] for r in rooms],
                           format_func=lambda i: next(
                               (r["name"] for r in rooms if r["id"] == i), i))
        if st.button("🗑 删除房间", key="del_room"):
            rm("hr_rooms", rid)
            st.rerun()

with tabs[2]:
    st.subheader("租客")
    with st.form("tenant_form", clear_on_submit=True):
        a, b = st.columns(2)
        with a:
            tname = st.text_input("姓名")
            phone = st.text_input("电话")
        with b:
            idno = st.text_input("证件号")
            tnote = st.text_input("备注")
        if st.form_submit_button("➕ 添加租客", type="primary"):
            ok, err = put("hr_tenants", {"id": uid(), "name": tname, "phone": phone,
                                         "idno": idno, "note": tnote})
            st.success("已添加") if ok else st.error(f"失败：{err}")
            st.rerun()
    if tenants:
        df = pd.DataFrame(tenants)[["id", "name", "phone", "idno", "note"]]
        df.columns = ["ID", "姓名", "电话", "证件", "备注"]
        st.dataframe(df, use_container_width=True, hide_index=True)

with tabs[3]:
    st.subheader("租赁合同")
    if not rooms or not tenants:
        st.info("先添加房间和租客")
    else:
        with st.form("lease_form", clear_on_submit=True):
            a, b, c = st.columns(3)
            with a:
                lr = st.selectbox("房间", [r["id"] for r in rooms],
                                  format_func=lambda i: next(
                                      (r["name"] for r in rooms if r["id"] == i), i))
                lt = st.selectbox("租客", [t["id"] for t in tenants],
                                  format_func=lambda i: next(
                                      (t["name"] for t in tenants if t["id"] == i), i))
            with b:
                start = st.date_input("起租日", dt.date.today())
                end = st.date_input("到期日", dt.date.today() + dt.timedelta(days=365))
            with c:
                rent2 = st.number_input("合同月租", 0.0, 100000.0, 2000.0, 100.0)
                dep = st.number_input("押金", 0.0, 100000.0, 2000.0, 100.0)
            if st.form_submit_button("➕ 新建合同", type="primary"):
                ok, err = put("hr_leases", {
                    "id": uid(), "room_id": lr, "tenant_id": lt,
                    "start": str(start), "end": str(end),
                    "rent": rent2, "deposit": dep, "active": True})
                if ok:
                    put("hr_rooms", {"id": lr, "status": "已租"}, on="id")
                    st.success("已创建")
                else:
                    st.error(f"失败：{err}")
                st.rerun()
        if leases:
            rn = {r["id"]: r["name"] for r in rooms}
            tn = {t["id"]: t["name"] for t in tenants}
            rows = [{"房间": rn.get(l.get("room_id"), "?"),
                     "租客": tn.get(l.get("tenant_id"), "?"),
                     "起": l.get("start"), "止": l.get("end"),
                     "月租": l.get("rent"), "押金": l.get("deposit"),
                     "生效": "是" if l.get("active") else "否"}
                    for l in leases]
            st.dataframe(pd.DataFrame(rows), use_container_width=True,
                         hide_index=True)

with tabs[4]:
    st.subheader("收租台账")
    if not leases:
        st.info("先建合同")
    else:
        rn = {r["id"]: r["name"] for r in rooms}
        m0 = dt.date.today().strftime("%Y-%m")
        a, b = st.columns(2)
        with a:
            m = st.text_input("月份(YYYY-MM)", value=m0, key="pay_month")
        with b:
            if st.button("🔄 生成本月应收", key="gen_bill"):
                n = 0
                for l in leases:
                    if not l.get("active"):
                        continue
                    if any(str(p.get("lease_id")) == l["id"]
                           and str(p.get("month")) == m and p.get("kind") == "租金"
                           for p in pays):
                        continue
                    put("hr_payments", {"id": uid(), "lease_id": l["id"],
                                        "room_id": l.get("room_id"),
                                        "month": m, "kind": "租金",
                                        "amount": l.get("rent"),
                                        "status": "未收", "paid_at": ""})
                    n += 1
                st.success(f"生成 {n} 条应收")
                st.rerun()
        if pays:
            df = pd.DataFrame(pays)
            df["房间"] = df["room_id"].map(rn).fillna("?")
            show = df[df["month"].astype(str) == m][["房间", "kind", "amount",
                                                     "status", "paid_at", "id"]]
            st.dataframe(show, use_container_width=True, hide_index=True)
            todo = [p for p in pays if str(p.get("month")) == m
                    and p.get("status") == "未收"]
            if todo:
                pid = st.selectbox("登记收款", [p["id"] for p in todo],
                                   format_func=lambda i: next(
                                       (f"{rn.get(p.get('room_id'), '?')} "
                                        f"{p.get('kind')} {money(p.get('amount'))}"
                                        for p in pays if p["id"] == i), i))
                if st.button("✅ 标记已收", key="mark_paid"):
                    p0 = next(p for p in pays if p["id"] == pid)
                    put("hr_payments", {**p0, "status": "已收",
                                        "paid_at": str(dt.date.today())})
                    st.rerun()

with tabs[5]:
    st.subheader("支出")
    with st.form("exp_form", clear_on_submit=True):
        a, b = st.columns(2)
        with a:
            em = st.text_input("月份", value=dt.date.today().strftime("%Y-%m"))
            item = st.text_input("项目", placeholder="水电/维修/物业")
        with b:
            amt = st.number_input("金额", 0.0, 1000000.0, 0.0, 10.0)
            note = st.text_input("备注")
        if st.form_submit_button("➕ 添加支出", type="primary"):
            ok, err = put("hr_expenses", {"id": uid(), "month": em, "item": item,
                                          "amount": amt, "note": note})
            st.success("已添加") if ok else st.error(f"失败：{err}")
            st.rerun()
    if exps:
        st.dataframe(pd.DataFrame(exps)[["month", "item", "amount", "note"]],
                     use_container_width=True, hide_index=True)

with tabs[6]:
    st.subheader("数据导出 / 云端备份")
    st.caption("每次增删改都会自动备份到云端（60 秒内合并一次），"
               "并每天留一份快照。建议每周再下载一次本地 CSV。")
    _last = st.session_state.get("_bk_last") or "尚未备份"
    _c1, _c2 = st.columns(2)
    with _c1:
        st.caption(f"最近备份：{_last}｜目标：{BACKUP_REPO}")
        if st.button("☁️ 立即备份到云端", key="bk_now"):
            ok, err = backup_now()
            st.success("已备份") if ok else st.error(f"失败：{err}")
    with _c2:
        _bk_txt = _bk_get("latest.json")
        if _bk_txt:
            st.download_button("💾 下载云端备份 JSON",
                               _bk_txt.encode("utf-8"),
                               file_name="house_backup.json",
                               mime="application/json", key="bk_dl")
            if st.button("♻️ 从云端备份恢复", key="bk_restore"):
                import json as _j
                d = _j.loads(_bk_txt)
                n = 0
                for t, rows in (d.get("tables") or {}).items():
                    for r in rows or []:
                        ok, _e = put(t, r)
                        n += 1 if ok else 0
                st.success(f"已恢复 {n} 条")
        else:
            st.caption("还没有云端备份")
    st.markdown("---")
    for name, data in (("房间", rooms), ("租客", tenants), ("合同", leases),
                       ("收租", pays), ("支出", exps)):
        if data:
            buf = io.StringIO()
            pd.DataFrame(data).to_csv(buf, index=False)
            st.download_button(f"💾 下载{name} CSV",
                               buf.getvalue().encode("utf-8-sig"),
                               file_name=f"{name}.csv", mime="text/csv",
                               key=f"dl_{name}")

if IS_ADMIN and len(tabs) >= 8:
    with tabs[7]:
        st.subheader("用户管理")
        users = q("hr_users")
        if users:
            st.dataframe(pd.DataFrame(
                [{"用户名": u.get("username"), "角色": u.get("role"),
                  "状态": "启用" if u.get("active", True) else "停用",
                  "创建": u.get("created_at")} for u in users]),
                use_container_width=True, hide_index=True)
            sel = st.selectbox("选择用户", [u["id"] for u in users],
                               format_func=lambda i: next(
                                   (u["username"] for u in users if u["id"] == i), i))
            c1, c2 = st.columns(2)
            with c1:
                tmp = st.text_input("重置密码为", type="password", key="adm_reset")
                if st.button("🔁 重置密码", key="adm_reset_go"):
                    row = next(u for u in users if u["id"] == sel)
                    if len(tmp) < 6:
                        st.error("至少 6 位")
                    else:
                        ok, err = put("hr_users", {**row, "pwd": hash_pwd(tmp)})
                        st.success("已重置") if ok else st.error(err)
            with c2:
                row = next(u for u in users if u["id"] == sel)
                if row["username"] != ME["username"]:
                    if st.button("🚫 停用 / 启用", key="adm_toggle"):
                        put("hr_users", {**row, "active": not row.get("active", True)})
                        st.rerun()

# 每次打开页面时检查是否需要自动备份
try:
    maybe_auto_backup()
except Exception:
    pass
