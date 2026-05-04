# -*- coding: utf-8 -*-
"""
智能点餐系统 - Streamlit 服务端管理界面
==========================================
本文件是智能点餐系统的服务端管理界面，使用Streamlit框架开发。

功能说明：
1. 实时显示所有订单
2. 显示呼叫服务请求
3. 管理订单状态（待处理→已确认→已完成）
4. 查看聊天消息
5. 查看菜单统计

Streamlit特点：
- 纯Python开发，无需HTML/CSS/JS
- 自动生成美观的Web界面
- 支持实时更新（自动刷新）
- 适合数据展示和简单管理界面

作者：智能点餐系统
版本：v2.0
"""

import streamlit as st
import requests
import time
from datetime import datetime

# ===================== 页面配置 =====================

st.set_page_config(
    page_title="智能点餐系统 - 服务端管理",
    page_icon="🍜",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ===================== API基础配置 =====================

API_BASE_URL = "http://localhost:8000"

def get_api_url(endpoint: str) -> str:
    """
    构建完整的API URL

    参数：
        endpoint: API端点路径，例如 "/api/menu"
    返回：
        完整的API URL
    """
    return f"{API_BASE_URL}{endpoint}"

def fetch_menu():
    """
    获取菜单数据

    返回：
        dict: 包含categories和menu的字典
    """
    try:
        response = requests.get(get_api_url("/api/menu"), timeout=5)
        if response.status_code == 200:
            return response.json()
    except requests.exceptions.RequestException as e:
        st.error(f"获取菜单失败：{e}")
    return {"categories": [], "menu": {}}

def fetch_orders():
    """
    获取所有订单

    返回：
        list: 订单列表
    """
    try:
        response = requests.get(get_api_url("/api/orders"), timeout=5)
        if response.status_code == 200:
            return response.json().get("orders", [])
    except requests.exceptions.RequestException as e:
        st.error(f"获取订单失败：{e}")
    return []

def fetch_calls():
    """
    获取所有呼叫服务记录

    返回：
        list: 呼叫记录列表
    """
    try:
        response = requests.get(get_api_url("/api/calls"), timeout=5)
        if response.status_code == 200:
            return response.json().get("calls", [])
    except requests.exceptions.RequestException as e:
        st.error(f"获取呼叫记录失败：{e}")
    return []

def fetch_chat_messages():
    """
    获取聊天消息

    返回：
        list: 消息列表
    """
    try:
        response = requests.get(get_api_url("/api/chat"), timeout=5)
        if response.status_code == 200:
            return response.json().get("messages", [])
    except requests.exceptions.RequestException as e:
        st.error(f"获取聊天消息失败：{e}")
    return []

def update_order_status(order_id: str, status: str):
    """
    更新订单状态

    参数：
        order_id: 订单编号
        status: 新状态
    返回：
        bool: 是否成功
    """
    try:
        response = requests.put(
            get_api_url(f"/api/order/{order_id}/status"),
            params={"status": status},
            timeout=5
        )
        return response.status_code == 200
    except requests.exceptions.RequestException as e:
        st.error(f"更新订单状态失败：{e}")
        return False

def delete_call(call_id: int):
    """
    删除呼叫记录

    参数：
        call_id: 呼叫记录ID
    返回：
        bool: 是否成功
    """
    try:
        response = requests.delete(get_api_url(f"/api/call/{call_id}"), timeout=5)
        return response.status_code == 200
    except requests.exceptions.RequestException as e:
        st.error(f"删除呼叫记录失败：{e}")
        return False

def send_chat_message(sender: str, content: str):
    """
    发送聊天消息

    参数：
        sender: 发送者名称
        content: 消息内容
    返回：
        bool: 是否成功
    """
    try:
        response = requests.post(
            get_api_url("/api/chat"),
            json={"sender": sender, "content": content},
            timeout=5
        )
        return response.status_code == 200
    except requests.exceptions.RequestException as e:
        st.error(f"发送消息失败：{e}")
        return False

# ===================== 初始化Session State =====================

if "last_order_count" not in st.session_state:
    st.session_state.last_order_count = 0

if "last_call_count" not in st.session_state:
    st.session_state.last_call_count = 0

if "refresh_interval" not in st.session_state:
    st.session_state.refresh_interval = 3

if "play_sound" not in st.session_state:
    st.session_state.play_sound = True

# ===================== 侧边栏设置 =====================

with st.sidebar:
    st.header("⚙️ 设置")

    st.session_state.refresh_interval = st.slider(
        "自动刷新间隔（秒）",
        min_value=1,
        max_value=30,
        value=3,
        step=1
    )

    st.session_state.play_sound = st.checkbox(
        "新订单时播放提示音",
        value=True
    )

    st.divider()

    st.header("📊 统计信息")

    menu_data = fetch_menu()
    total_categories = len(menu_data.get("categories", []))
    total_dishes = sum(len(items) for items in menu_data.get("menu", {}).values())

    st.metric("菜单分类", total_categories)
    st.metric("菜品总数", total_dishes)

    orders = fetch_orders()
    pending_orders = len([o for o in orders if o.get("status") == "待处理"])

    st.metric("待处理订单", pending_orders)

    st.divider()

    st.caption("**智能点餐系统 v2.0**")
    st.caption("基于 FastAPI + Streamlit")

# ===================== 主页面标题 =====================

st.title("🍜 智能点餐系统 - 服务端管理")
st.caption(f"最后更新：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# ===================== 选项卡布局 =====================

tab1, tab2, tab3, tab4 = st.tabs([
    "📋 订单管理",
    "📞 呼叫服务",
    "💬 在线聊天",
    "📊 数据概览"
])

# ===================== Tab 1: 订单管理 =====================

with tab1:
    st.header("订单列表")

    orders = fetch_orders()

    if not orders:
        st.info("暂无订单记录")
    else:
        # 按创建时间倒序排列
        orders_sorted = sorted(orders, key=lambda x: x.get("create_time", ""), reverse=True)

        # 待处理订单优先显示
        pending = [o for o in orders_sorted if o.get("status") == "待处理"]
        confirmed = [o for o in orders_sorted if o.get("status") == "已确认"]
        completed = [o for o in orders_sorted if o.get("status") == "已完成"]

        # 检测新订单
        current_pending = len(pending)
        if current_pending > st.session_state.last_order_count:
            st.balloons()
            st.session_state.last_order_count = current_pending

        if pending:
            st.subheader(f"⏳ 待处理订单 ({len(pending)})")
            cols = st.columns(3)

            for idx, order in enumerate(pending):
                with cols[idx % 3]:
                    with st.container():
                        st.markdown("""
                        <style>
                        .order-card {
                            border: 2px solid #FF6B35;
                            border-radius: 10px;
                            padding: 15px;
                            margin: 5px;
                            background-color: #FFF5F2;
                        }
                        </style>
                        """, unsafe_allow_html=True)

                        col1, col2 = st.columns([3, 1])

                        with col1:
                            st.markdown(f"**订单号：** `{order.get('order_id', 'N/A')}`")
                            st.markdown(f"**桌号：** {order.get('table_id', 'N/A')}")
                            st.markdown(f"**金额：** ¥{order.get('total_price', 0)}")

                            items_text = "、".join([
                                f"{item.get('name', '')}×{item.get('quantity', 0)}"
                                for item in order.get('items', [])
                            ])
                            st.caption(items_text[:50] + "..." if len(items_text) > 50 else items_text)

                            st.caption(f"⏰ {order.get('create_time', 'N/A')}")

                        with col2:
                            new_status = st.selectbox(
                                "状态",
                                ["待处理", "已确认", "已完成"],
                                index=0,
                                key=f"status_{order.get('order_id')}"
                            )

                            if new_status != order.get("status"):
                                if st.button("更新", key=f"btn_{order.get('order_id')}"):
                                    if update_order_status(order.get("order_id"), new_status):
                                        st.success("状态已更新")
                                        st.rerun()

                        st.divider()

        if confirmed:
            st.subheader(f"🔄 已确认订单 ({len(confirmed)})")
            for order in confirmed[:6]:
                with st.expander(f"订单 {order.get('order_id')} - 桌号 {order.get('table_id')} - ¥{order.get('total_price', 0)}"):
                    st.json(order)

                    new_status = st.selectbox(
                        "更新状态",
                        ["待处理", "已确认", "已完成"],
                        index=1,
                        key=f"status_c_{order.get('order_id')}"
                    )

                    if new_status != order.get("status"):
                        if st.button("更新", key=f"btn_c_{order.get('order_id')}"):
                            if update_order_status(order.get("order_id"), new_status):
                                st.success("状态已更新")
                                st.rerun()

        if completed:
            st.subheader(f"✅ 已完成订单 ({len(completed)})")
            with st.expander("查看已完成订单"):
                for order in completed[:10]:
                    st.text(f"#{order.get('order_id')} - 桌号{order.get('table_id')} - ¥{order.get('total_price', 0)} - {order.get('create_time', '')}")

# ===================== Tab 2: 呼叫服务 =====================

with tab2:
    st.header("呼叫服务记录")

    calls = fetch_calls()

    if not calls:
        st.info("暂无呼叫记录")
    else:
        # 按时间倒序
        calls_sorted = sorted(calls, key=lambda x: x.get("create_time", ""), reverse=True)

        current_call_count = len(calls_sorted)
        if current_call_count > st.session_state.last_call_count:
            st.session_state.last_call_count = current_call_count

        cols = st.columns(4)

        for idx, call in enumerate(calls_sorted):
            with cols[idx % 4]:
                with st.container():
                    st.markdown("""
                    <style>
                    .call-card {
                        border: 2px solid #FFC107;
                        border-radius: 10px;
                        padding: 15px;
                        margin: 5px;
                        background-color: #FFFDE7;
                        text-align: center;
                    }
                    </style>
                    """, unsafe_allow_html=True)

                    st.markdown(f"### 📞 桌号：{call.get('table_id', 'N/A')}")
                    st.markdown(f"**类型：** {call.get('call_type', '服务呼叫')}")
                    st.markdown(f"**时间：** {call.get('create_time', 'N/A')}")

                    if st.button("✅ 已处理", key=f"del_call_{call.get('id')}"):
                        if delete_call(call.get("id")):
                            st.success("已标记已处理")
                            st.rerun()

                    st.divider()

# ===================== Tab 3: 在线聊天 =====================

with tab3:
    st.header("在线聊天")

    messages = fetch_chat_messages()

    if not messages:
        st.info("暂无聊天记录")
    else:
        messages_sorted = sorted(messages, key=lambda x: x.get("timestamp", ""), reverse=True)

        for msg in messages_sorted[:50]:
            if msg.get("sender") == "服务员":
                st.chat_message("assistant").text(
                    f"**服务员**：{msg.get('content', '')}"
                )
            else:
                st.chat_message("user").text(
                    f"**{msg.get('sender', '匿名')}**：{msg.get('content', '')}"
                )

    st.divider()

    col1, col2 = st.columns([3, 1])

    with col1:
        chat_input = st.text_input("输入回复内容", placeholder="输入回复内容后点击发送...")

    with col2:
        st.write("")  # 占位

    if st.button("📤 发送", use_container_width=True):
        if chat_input:
            if send_chat_message("服务员", chat_input):
                st.success("消息已发送")
                st.rerun()
        else:
            st.warning("请输入消息内容")

# ===================== Tab 4: 数据概览 =====================

with tab4:
    st.header("数据概览")

    menu_data = fetch_menu()

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("菜单分类", len(menu_data.get("categories", [])))

    with col2:
        total_dishes = sum(len(items) for items in menu_data.get("menu", {}).values())
        st.metric("菜品总数", total_dishes)

    with col3:
        orders = fetch_orders()
        st.metric("订单总数", len(orders))

    with col4:
        today_orders = len([
            o for o in orders
            if o.get("create_time", "").startswith(datetime.now().strftime("%Y-%m-%d"))
        ])
        st.metric("今日订单", today_orders)

    st.divider()

    st.subheader("📋 菜单分类")

    for category in menu_data.get("categories", []):
        items = menu_data.get("menu", {}).get(category, [])

        with st.expander(f"{category} ({len(items)}道菜)"):
            for item in items:
                st.text(f"• {item.get('name', '')} - ¥{item.get('price', 0)}")

    st.divider()

    st.subheader("💰 订单金额统计")

    if orders:
        total_revenue = sum(o.get("total_price", 0) for o in orders)
        st.metric("总营业额", f"¥{total_revenue:.2f}")

        today_revenue = sum(
            o.get("total_price", 0)
            for o in orders
            if o.get("create_time", "").startswith(datetime.now().strftime("%Y-%m-%d"))
        )
        st.metric("今日营业额", f"¥{today_revenue:.2f}")

# ===================== 自动刷新 =====================

time.sleep(0.1)
st.rerun()
