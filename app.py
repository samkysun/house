# -*- coding: utf-8 -*-
"""房屋出租管理（加载器）：真实代码存放在私有仓库，这里只做加载"""
import base64
import json
import re
import urllib.request

import streamlit as st

st.set_page_config(page_title="房屋出租管理", page_icon="🏠", layout="wide")


def _sec(k, d=""):
    try:
        return st.secrets.get(k, d)
    except Exception:
        return d


_tok = _sec("BACKUP_GH_TOKEN")
_repo = _sec("BACKUP_GH_REPO", "samkysun/house-backup")

if not _tok:
    st.error("还没有配置 BACKUP_GH_TOKEN，请到 Streamlit → Manage app → "
             "Settings → Secrets 里加上：\n\n"
             'BACKUP_GH_TOKEN = "你的 GitHub 令牌"\n'
             'BACKUP_GH_REPO  = "samkysun/house-backup"')
    st.stop()

_url = f"https://api.github.com/repos/{_repo}/contents/code/app.py?ref=main"
try:
    _rq = urllib.request.Request(
        _url, headers={"Authorization": f"Bearer {_tok}",
                       "Accept": "application/vnd.github+json",
                       "User-Agent": "house-loader"})
    _d = json.loads(urllib.request.urlopen(_rq, timeout=60).read().decode())
    _code = base64.b64decode(_d["content"]).decode("utf-8")
except Exception as _e:
    st.error(f"读取程序失败：{type(_e).__name__}: {str(_e)[:150]}")
    st.stop()

# 去掉重复的 set_page_config（加载器已经调用过）
_code = re.sub(r"^\s*st\.set_page_config\([^)]*\)\s*$", "", _code, flags=re.M)
exec(compile(_code, "house_app", "exec"), globals())
# build 2026-12-05 20:15:34
