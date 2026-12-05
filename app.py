# -*- coding: utf-8 -*-
"""房屋出租管理系统（Streamlit + Supabase）"""
import datetime as dt
import io

import pandas as pd
import streamlit as st

st.set_page_config(page_title="房屋出租管理", page_icon="🏠", layout="wide")


# ---------------- 配置 ----------------
def cfg(k, default=""):
    try:
        return st.secrets.get(k, default)
    except Exception:
        return os.environ.get(k, default)


import os

SUPABASE_URL = cfg("SUPABASE_URL", "https://cikdvnuigdmvlyziatfs.supabase.co")
SUPABASE_KEY = cfg("SUPABASE_KEY", "")
ADMIN_USER = cfg("ADMIN_USER", "house888")
ADMIN_PASS = cfg("ADMIN_PASS", "house888")


@st.cache_resource
def sb():
    if not SUPABASE_KEY:
        return None
    from supabase import create_client
    return create_client(SUPABASE_URL, SUPABASE_KEY)


def q(table, **kw):
    c = sb()
    if not c:
        return []
    try:
        t = c.table(table).select("*")
        for k, v in kw.items():
            t = t.eq(k, v)
        return t.execute().data or []
    except Exception:
        return []


def put(table, row, on="id"):
    c = sb()
    if not c:
        return False, "未配置 SUPABASE_KEY"
    try:
        c.table(table).upsert(row, on_conflict=on).execute()
        return True, ""
    except Exception as e:
        return False, str(e)[:160]


def rm(table, rid):
    c = sb()
    if not c:
        return False
    try:
        c.table(table).delete().eq("id", rid).execute()
        return True
    except Exception:
        return False


def uid():
    import uuid
    return uuid.uuid4().hex[:12]


def money(x):
    try:
        return f"{float(x):,.2f}"
    except Exception:
        return "0.00"


# ---------------- 登录 ----------------
if "auth" not in st.session_state:
    st.session_state.auth = False
if not st.session_state.auth:
    st.title("🏠 房屋出租管理系统")
    un = st.text_input("用户名", value="house888")
    pw = st.text_input("密码", type="password")
    if st.button("进入", type="primary"):
        if un.strip() == ADMIN_USER and pw == ADMIN_PASS:
            st.session_state.auth = True
            st.rerun()
        else:
            st.error("密码不对")
    st.stop()

st.title("🏠 房屋出租管理")
if not SUPABASE_KEY:
    st.error("还没有配置 SUPABASE_KEY：请到 .streamlit/secrets.toml 填入 "
             "Supabase 的 anon key（Project Settings → API → anon public）。")
    st.stop()

tabs = st.tabs(["📊 概览", "🏠 房源", "👤 租客", "📄 合同", "💰 收租台账", "🧾 支出", "⚙️ 数据"])

rooms = q("hr_rooms")
tenants = q("hr_tenants")
leases = q("hr_leases")
pays = q("hr_payments")
exps = q("hr_expenses")

# ---------------- 概览 ----------------
with tabs[0]:
    c1, c2, c3, c4 = st.columns(4)
    total_rooms = len(rooms)
    rented = sum(1 for r in rooms if str(r.get("status")) == "已租")
    c1.metric("房间总数", total_rooms)
    c2.metric("已租", rented)
    c3.metric("出租率", f"{(rented/total_rooms*100 if total_rooms else 0):.0f}%")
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

    # 欠费提醒
    due = [p for p in pays if str(p.get("status")) == "未收"]
    if due:
        st.warning(f"有 {len(due)} 笔未收租金，合计 "
                   f"{money(sum(float(p.get('amount') or 0) for p in due))}")

# ---------------- 房源 ----------------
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

# ---------------- 租客 ----------------
with tabs[2]:
    st.subheader("租客")
    with st.form("tenant_form", clear_on_submit=True):
        a, b, c = st.columns(3)
        with a:
            tname = st.text_input("姓名")
            phone = st.text_input("电话")
        with b:
            idno = st.text_input("证件号")
            tnote = st.text_input("备注")
        with c:
            st.write("")
            st.write("")
            st.caption("一份合同只能绑定一个租客")
        if st.form_submit_button("➕ 添加租客", type="primary"):
            ok, err = put("hr_tenants", {"id": uid(), "name": tname, "phone": phone,
                                         "idno": idno, "note": tnote})
            st.success("已添加") if ok else st.error(f"失败：{err}")
            st.rerun()
    if tenants:
        df = pd.DataFrame(tenants)[["id", "name", "phone", "idno", "note"]]
        df.columns = ["ID", "姓名", "电话", "证件", "备注"]
        st.dataframe(df, use_container_width=True, hide_index=True)

# ---------------- 合同 ----------------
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
            rows = []
            for l in leases:
                rows.append({"房间": rn.get(l.get("room_id"), "?"),
                             "租客": tn.get(l.get("tenant_id"), "?"),
                             "起": l.get("start"), "止": l.get("end"),
                             "月租": l.get("rent"), "押金": l.get("deposit"),
                             "生效": "是" if l.get("active") else "否",
                             "ID": l.get("id")})
            st.dataframe(pd.DataFrame(rows), use_container_width=True,
                         hide_index=True)

# ---------------- 收租台账 ----------------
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
                                       (f"{rn.get(p.get('room_id'),'?')} {p.get('kind')} "
                                        f"{money(p.get('amount'))}" for p in pays
                                        if p["id"] == i), i))
                if st.button("✅ 标记已收", key="mark_paid"):
                    p0 = next(p for p in pays if p["id"] == pid)
                    put("hr_payments", {**p0, "status": "已收",
                                        "paid_at": str(dt.date.today())})
                    st.rerun()

# ---------------- 支出 ----------------
with tabs[5]:
    st.subheader("支出")
    with st.form("exp_form", clear_on_submit=True):
        a, b, c = st.columns(3)
        with a:
            em = st.text_input("月份", value=dt.date.today().strftime("%Y-%m"))
            item = st.text_input("项目", placeholder="水电/维修/物业")
        with b:
            amt = st.number_input("金额", 0.0, 1000000.0, 0.0, 10.0)
            note = st.text_input("备注")
        with c:
            st.write("")
            st.write("")
        if st.form_submit_button("➕ 添加支出", type="primary"):
            ok, err = put("hr_expenses", {"id": uid(), "month": em, "item": item,
                                          "amount": amt, "note": note})
            st.success("已添加") if ok else st.error(f"失败：{err}")
            st.rerun()
    if exps:
        st.dataframe(pd.DataFrame(exps)[["month", "item", "amount", "note"]],
                     use_container_width=True, hide_index=True)

# ---------------- 数据 ----------------
with tabs[6]:
    st.subheader("数据导出 / 备份")
    st.caption("建议每周点一次下载，留一份本地备份。")
    for name, data in (("房间", rooms), ("租客", tenants), ("合同", leases),
                       ("收租", pays), ("支出", exps)):
        if data:
            buf = io.StringIO()
            pd.DataFrame(data).to_csv(buf, index=False)
            st.download_button(f"💾 下载{name} CSV",
                               buf.getvalue().encode("utf-8-sig"),
                               file_name=f"{name}.csv", mime="text/csv",
                               key=f"dl_{name}")
