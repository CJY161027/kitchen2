# -*- coding: utf-8 -*-
"""
智能点餐系统 - 后端服务 (FastAPI)
===================================
本文件是智能点餐系统的后端服务，使用FastAPI框架提供REST API和WebSocket支持。

主要功能：
1. 提供HTTP API接口，处理客户端请求
2. 提供WebSocket实时通信（备用方案）
3. 管理菜单数据、订单记录、呼叫服务、聊天消息
4. 支持CORS跨域资源共享

FastAPI是一个现代、快速的Python Web框架，特点：
- 自动生成API文档（访问 /docs）
- 内置WebSocket支持
- 自动类型检查
- 高性能（基于Starlette）

作者：智能点餐系统
版本：v2.0
"""

import json
import os
import time
from datetime import datetime
from typing import Dict, List, Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

# ===================== 数据模型定义 =====================

class OrderItem(BaseModel):
    """订单条目模型 - 表示订单中的一个菜品"""
    name: str
    quantity: int

class OrderRequest(BaseModel):
    """订单请求模型 - 客户端提交订单时的数据结构"""
    table_id: str
    items: List[OrderItem]
    total_price: float

class CallServiceRequest(BaseModel):
    """呼叫服务请求模型"""
    table_id: str
    call_type: str = "服务呼叫"

class OrderStatusUpdate(BaseModel):
    """订单状态更新请求模型"""
    status: str

class ChatMessage(BaseModel):
    """聊天消息模型"""
    sender: str
    content: str

# ===================== FastAPI应用初始化 =====================

app = FastAPI(
    title="智能点餐系统 API",
    description="提供菜单查询、订单管理、呼叫服务、在线聊天等功能",
    version="2.0"
)

# 配置CORS（跨域资源共享），允许网页客户端跨域访问API
# 这样网页可以直接从浏览器访问API，无需代理
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ===================== 全局数据存储 =====================

class DataStore:
    """
    数据存储类 - 存储应用的所有运行时数据
    使用单例模式，确保全局只有一个数据实例
    """

    def __init__(self):
        # 从JSON文件加载菜单数据
        self.menu_data: Dict = {}
        # 存储所有订单记录
        self.orders: List[Dict] = []
        # 存储呼叫服务记录
        self.calls: List[Dict] = []
        # 存储聊天消息
        self.chat_messages: List[Dict] = []
        # WebSocket连接管理器（按频道分组）
        # channel_id -> [connections]
        # 支持固定频道：customer, kitchen, admin
        # 支持动态频道：1-100（桌号）
        self.ws_channels: Dict[str, List[WebSocket]] = {
            "customer": [],    # 顾客端默认频道
            "kitchen": [],     # 厨师端默认频道
            "admin": []        # 管理端默认频道
        }
        # 最后一次更新的时间戳（用于轮询）
        self.last_update: float = time.time()
        # 订单计数器
        self.order_counter: int = 0

    def load_menu(self):
        """从menu_data.json文件加载菜单数据"""
        json_file = "menu_data.json"
        try:
            if os.path.exists(json_file):
                with open(json_file, encoding="utf-8") as f:
                    self.menu_data = json.load(f)
                print(f"[{self.get_time()}] 菜单数据加载成功，共 {len(self.menu_data)} 个分类")
            else:
                print(f"[{self.get_time()}] 警告：菜单数据文件 {json_file} 不存在")
                self.menu_data = {}
        except json.JSONDecodeError as e:
            print(f"[{self.get_time()}] JSON解析错误：{e}")
            self.menu_data = {}

    def save_menu(self):
        """保存菜单数据到JSON文件"""
        json_file = "menu_data.json"
        try:
            with open(json_file, "w", encoding="utf-8") as f:
                json.dump(self.menu_data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[{self.get_time()}] 保存菜单失败：{e}")

    def get_time(self):
        """获取当前时间字符串"""
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def add_channel_connection(self, channel_id: str, websocket: WebSocket):
        """添加WebSocket连接到指定频道"""
        if channel_id not in self.ws_channels:
            self.ws_channels[channel_id] = []
        if websocket not in self.ws_channels[channel_id]:
            self.ws_channels[channel_id].append(websocket)
            print(f"[{self.get_time()}] WebSocket连接已添加到频道: {channel_id}")

    def remove_channel_connection(self, websocket: WebSocket):
        """从所有频道移除WebSocket连接"""
        for channel_id, connections in self.ws_channels.items():
            if websocket in connections:
                connections.remove(websocket)
                print(f"[{self.get_time()}] WebSocket连接已从频道移除: {channel_id}")
                break

    def notify_update(self):
        """通知所有客户端有数据更新（更新最后更新时间戳）"""
        self.last_update = time.time()

    def generate_order_id(self):
        """生成唯一的订单编号"""
        self.order_counter += 1
        return f"ORD{self.order_counter}{int(time.time())}"

# 创建全局数据存储实例
data_store = DataStore()

# ===================== 静态文件服务 =====================

# 提供网页客户端的静态文件服务
# 当用户访问根路径时，返回index.html
@app.get("/")
async def root():
    """返回网页客户端首页"""
    return FileResponse("index.html", media_type="text/html")

# 提供厨师端页面的静态文件服务
# 当用户访问/kitchen路径时，返回kitchen.html
@app.get("/kitchen")
async def kitchen():
    """返回厨师端首页"""
    return FileResponse("kitchen.html", media_type="text/html")

# ===================== 菜单API接口 =====================

@app.get("/api/menu")
async def get_menu():
    """
    获取菜单数据

    返回所有分类下的菜品列表

    返回示例：
    {
        "categories": ["主食", "荤菜", ...],
        "menu": {
            "主食": [{"name": "白米饭", "price": 2, "category": "主食"}, ...],
            ...
        }
    }
    """
    categories = list(data_store.menu_data.keys())
    return {
        "categories": categories,
        "menu": data_store.menu_data
    }

# ===================== 订单API接口 =====================

@app.post("/api/order")
async def create_order(order: OrderRequest):
    """
    提交新订单

    参数：
        - table_id: 桌号
        - items: 菜品列表，每个菜品包含名称和数量
        - total_price: 总价

    返回：
        - order_id: 生成的订单编号
        - status: 订单状态
    """
    order_id = data_store.generate_order_id()

    order_record = {
        "order_id": order_id,
        "table_id": order.table_id,
        "items": [{"name": item.name, "quantity": item.quantity} for item in order.items],
        "total_price": order.total_price,
        "status": "待处理",
        "create_time": data_store.get_time()
    }

    data_store.orders.append(order_record)
    data_store.notify_update()

    print(f"[{data_store.get_time()}] 新订单 - 编号：{order_id}，桌号：{order.table_id}，金额：{order.total_price}元")

    return {
        "order_id": order_id,
        "status": "订单已提交",
        "create_time": order_record["create_time"]
    }

@app.get("/api/orders")
async def get_orders(table_id: Optional[str] = Query(None)):
    """
    获取订单列表

    参数：
        - table_id: 可选，按桌号筛选订单

    返回：
        - orders: 订单列表
    """
    if table_id:
        filtered_orders = [o for o in data_store.orders if o["table_id"] == table_id]
        return {"orders": filtered_orders}
    return {"orders": data_store.orders}

@app.get("/api/orders/last-update")
async def get_orders_last_update():
    """
    获取订单最后更新时间（用于轮询）

    客户端可以通过定期调用此接口来检查数据是否更新
    如果返回的last_update时间戳与本地记录不同，说明有新数据
    """
    return {"last_update": data_store.last_update}

@app.get("/api/orders/poll")
async def poll_orders(since: float = Query(...)):
    """
    轮询订单更新

    参数：
        - since: 客户端记录的最后一个更新时间戳

    返回：
        - orders: 自指定时间以来所有订单
        - last_update: 当前最新更新时间
        - has_new: 是否有新订单
    """
    has_new = data_store.last_update > since
    return {
        "orders": data_store.orders if has_new else [],
        "last_update": data_store.last_update,
        "has_new": has_new
    }

@app.put("/api/order/{order_id}/status")
async def update_order_status(order_id: str, request: OrderStatusUpdate):
    """
    更新订单状态

    参数：
        - order_id: 订单编号
        - request: 包含status的请求体
    """
    for order in data_store.orders:
        if order["order_id"] == order_id:
            order["status"] = request.status
            data_store.notify_update()
            return {"message": "状态更新成功"}

    raise HTTPException(status_code=404, detail="订单不存在")

# ===================== 呼叫服务API接口 =====================

@app.post("/api/call-service")
async def call_service(request: CallServiceRequest):
    """
    发起呼叫服务

    参数：
        - table_id: 桌号
        - call_type: 呼叫类型（默认：服务呼叫）
    """
    call_record = {
        "id": int(time.time() * 1000),
        "table_id": request.table_id,
        "call_type": request.call_type,
        "create_time": data_store.get_time()
    }

    data_store.calls.append(call_record)
    data_store.notify_update()

    print(f"[{data_store.get_time()}] 呼叫服务 - 桌号：{request.table_id}，类型：{request.call_type}")

    return {"message": "呼叫成功", "call_id": call_record["id"]}

@app.get("/api/calls")
async def get_calls():
    """获取所有呼叫服务记录"""
    return {"calls": data_store.calls}

@app.get("/api/calls/poll")
async def poll_calls(since: float = Query(...)):
    """
    轮询呼叫服务更新

    参数：
        - since: 客户端记录的最后一个更新时间戳
    """
    has_new = data_store.last_update > since
    return {
        "calls": data_store.calls[-10:] if has_new else [],
        "last_update": data_store.last_update,
        "has_new": has_new
    }

@app.delete("/api/call/{call_id}")
async def delete_call(call_id: int):
    """删除呼叫记录"""
    data_store.calls = [c for c in data_store.calls if c["id"] != call_id]
    data_store.notify_update()
    return {"message": "删除成功"}

# ===================== 聊天API接口 =====================

@app.get("/api/chat")
async def get_chat_messages():
    """获取聊天消息历史"""
    return {"messages": data_store.chat_messages[-50:]}

@app.post("/api/chat")
async def send_chat_message(message: ChatMessage):
    """
    发送聊天消息

    参数：
        - sender: 发送者名称
        - content: 消息内容
    """
    chat_record = {
        "sender": message.sender,
        "content": message.content,
        "timestamp": data_store.get_time()
    }

    data_store.chat_messages.append(chat_record)
    data_store.notify_update()

    return {"message": "发送成功"}

@app.get("/api/chat/poll")
async def poll_chat(since: float = Query(...)):
    """
    轮询聊天消息更新

    参数：
        - since: 客户端记录的最后一个更新时间戳
    """
    has_new = data_store.last_update > since
    return {
        "messages": data_store.chat_messages[-20:] if has_new else [],
        "last_update": data_store.last_update,
        "has_new": has_new
    }

# ===================== WebSocket实时通信（备用方案） =====================

@app.websocket("/ws/{channel_id}")
async def websocket_endpoint(websocket: WebSocket, channel_id: str):
    """
    WebSocket端点 - 提供实时双向通信（支持频道分组）

    参数：
        - channel_id: 频道ID
            - 固定频道：customer（顾客端）、kitchen（厨师端）、admin（管理端）
            - 动态频道：1-100（桌号）

    客户端可以通过WebSocket保持长连接，
    服务端可以主动推送消息给指定频道的客户端。

    消息格式：
    - {"type": "new_order", "data": {...}}
    - {"type": "service_call", "data": {...}}
    - {"type": "chat", "data": {...}}
    - {"type": "order_update", "data": {...}}
    """
    await websocket.accept()
    # 将连接添加到指定频道
    data_store.add_channel_connection(channel_id, websocket)

    try:
        while True:
            # 接收客户端发送的消息
            data = await websocket.receive_text()

            try:
                message = json.loads(data)
                msg_type = message.get("type")

                if msg_type == "ping":
                    # 客户端心跳检测
                    await websocket.send_text(json.dumps({"type": "pong"}))

                elif msg_type == "order":
                    # 新订单 - 顾客端发送
                    order_record = {
                        "order_id": data_store.generate_order_id(),
                        "table_id": channel_id,  # 使用频道ID作为桌号
                        "items": message["data"]["items"],
                        "total_price": message["data"]["total_price"],
                        "status": "待处理",
                        "create_time": data_store.get_time()
                    }
                    data_store.orders.append(order_record)
                    data_store.notify_update()

                    # 广播到厨师端和管理端频道
                    await broadcast_to_channel("kitchen", {
                        "type": "new_order",
                        "data": order_record
                    })
                    await broadcast_to_channel("admin", {
                        "type": "new_order",
                        "data": order_record
                    })
                    # 同时广播到对应的桌号频道，让顾客知道订单已接收
                    await broadcast_to_channel(channel_id, {
                        "type": "order_confirmed",
                        "data": order_record
                    })

                elif msg_type == "call_service":
                    # 呼叫服务 - 顾客端发送
                    call_record = {
                        "id": int(time.time() * 1000),
                        "table_id": channel_id,  # 使用频道ID作为桌号
                        "call_type": message["data"].get("call_type", "服务呼叫"),
                        "create_time": data_store.get_time()
                    }
                    data_store.calls.append(call_record)
                    data_store.notify_update()

                    # 广播到管理端频道
                    await broadcast_to_channel("admin", {
                        "type": "service_call",
                        "data": call_record
                    })

                elif msg_type == "chat":
                    # 聊天消息
                    chat_record = {
                        "sender": message["data"]["sender"],
                        "content": message["data"]["content"],
                        "table_id": channel_id,
                        "timestamp": data_store.get_time()
                    }
                    data_store.chat_messages.append(chat_record)
                    data_store.notify_update()

                    # 广播到所有相关频道
                    await broadcast_to_channel("customer", {
                        "type": "chat",
                        "data": chat_record
                    })
                    await broadcast_to_channel("admin", {
                        "type": "chat",
                        "data": chat_record
                    })
                    await broadcast_to_channel(channel_id, {
                        "type": "chat",
                        "data": chat_record
                    })

                elif msg_type == "order_status":
                    # 订单状态更新 - 厨师端发送
                    order_id = message["data"]["order_id"]
                    new_status = message["data"]["status"]

                    # 更新订单状态
                    for order in data_store.orders:
                        if order["order_id"] == order_id:
                            order["status"] = new_status
                            data_store.notify_update()
                            break

                    # 广播状态更新到相关频道
                    await broadcast_to_channel("customer", {
                        "type": "order_update",
                        "data": {"order_id": order_id, "status": new_status}
                    })
                    await broadcast_to_channel("admin", {
                        "type": "order_update",
                        "data": {"order_id": order_id, "status": new_status}
                    })
                    # 也广播到对应的桌号频道
                    table_id = message["data"].get("table_id")
                    if table_id:
                        await broadcast_to_channel(str(table_id), {
                            "type": "order_update",
                            "data": {"order_id": order_id, "status": new_status}
                        })

            except json.JSONDecodeError:
                print(f"[{data_store.get_time()}] WebSocket消息解析失败")

    except WebSocketDisconnect:
        # 客户端断开连接
        data_store.remove_channel_connection(websocket)

async def broadcast_to_channel(channel_id: str, message: dict):
    """广播消息给指定频道的所有WebSocket客户端"""
    message_json = json.dumps(message, ensure_ascii=False)
    disconnected = []

    if channel_id in data_store.ws_channels:
        for client in data_store.ws_channels[channel_id]:
            try:
                await client.send_text(message_json)
            except Exception:
                disconnected.append(client)

        # 移除断开的连接
        for client in disconnected:
            if client in data_store.ws_channels[channel_id]:
                data_store.ws_channels[channel_id].remove(client)

async def broadcast_to_all(message: dict):
    """广播消息给所有频道的客户端"""
    for channel_id in data_store.ws_channels:
        await broadcast_to_channel(channel_id, message)

# ===================== 应用启动和关闭事件 =====================

@app.on_event("startup")
async def startup_event():
    """应用启动时执行的初始化操作"""
    print("\n" + "=" * 50)
    print("    智能点餐系统 v2.0 启动中...")
    print("=" * 50)
    print(f"\n[{data_store.get_time()}] 加载菜单数据...")
    data_store.load_menu()
    print(f"\n[{data_store.get_time()}] API文档地址：http://localhost:8000/docs")
    print(f"[{data_store.get_time()}] 网页客户端：http://localhost:8000")
    print("\n" + "=" * 50 + "\n")

@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭时执行的清理操作"""
    print(f"\n[{data_store.get_time()}] 智能点餐系统已关闭")

# ===================== 静态文件服务 =====================

@app.get("/{path:path}")
async def serve_static(path: str):
    """
    静态文件服务 - 兜底路由
    当没有其他路由匹配时，尝试作为静态文件返回
    如果是HTML文件则返回内容，否则返回404
    """
    import os
    if path.endswith(".html") and os.path.exists(path):
        return FileResponse(path)
    return {"error": "Not found"}, 404

# ===================== 程序入口 =====================

def main():
    """
    主函数 - 直接运行此文件时执行

    使用uvicorn作为ASGI服务器启动应用
    uvicorn是一个轻量级的ASGI服务器
    """
    import uvicorn

    # 启动服务
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level="info"
    )

if __name__ == "__main__":
    main()
