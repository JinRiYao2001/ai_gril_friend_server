# API 接口文档

**Base URL**：`http://localhost:8000/api/v1`

需要登录的接口在 Header 中携带：
```
Authorization: Bearer <access_token>
```

时间字段统一为 ISO 8601 格式带时区，例：`2026-04-10T08:00:00+00:00`

---

## 公共数据结构

### User
```json
{
  "id": "uuid",
  "email": "string",
  "nickname": "string",
  "avatar_url": "string | null",
  "bio": "string | null",
  "created_at": "datetime"
}
```

### NPC
```json
{
  "id": "uuid",
  "name": "string",
  "avatar_url": "string | null",
  "bio": "string | null",
  "created_at": "datetime"
}
```

### Message
```json
{
  "id": "uuid",
  "thread_id": "string",
  "sender_id": "uuid | null",
  "sender_type": "user | npc | system",
  "content_type": "text | image | audio | system",
  "content": "string | null",
  "meta": "object | null",
  "is_read": "boolean",
  "created_at": "datetime"
}
```

### 错误响应格式
```json
{
  "detail": "错误说明"
}
```

---

## 认证 `/auth`

### 注册
`POST /auth/register`  **无需登录**

Request：
```json
{
  "email": "user@example.com",
  "password": "string",
  "nickname": "string"
}
```

Response `201`：
```json
{
  "access_token": "string",
  "token_type": "bearer"
}
```

| 错误码 | 说明 |
|--------|------|
| `409` | 邮箱已注册 |

---

### 登录
`POST /auth/login`  **无需登录**

Request：
```json
{
  "email": "user@example.com",
  "password": "string"
}
```

Response `200`：
```json
{
  "access_token": "string",
  "token_type": "bearer"
}
```

| 错误码 | 说明 |
|--------|------|
| `401` | 邮箱或密码错误 |
| `403` | 账号已禁用 |

---

### 登出
`POST /auth/logout`  **需要登录**

将当前 Token 加入黑名单，立即失效。

Response `200`：
```json
{ "message": "Logged out" }
```

---

### 获取当前用户信息
`GET /auth/me`  **需要登录**

Response `200`：[User](#user)

---

## 用户 `/users`

### 更新个人资料
`PATCH /users/me`  **需要登录**

Request（字段均可选，仅传需要修改的字段）：
```json
{
  "nickname": "string",
  "bio": "string"
}
```

Response `200`：[User](#user)

---

### 上传头像
`POST /users/me/avatar`  **需要登录**，`Content-Type: multipart/form-data`

| Form 字段 | 类型 | 说明 |
|-----------|------|------|
| `file` | File（必填） | 图片文件（jpg / png / webp） |

Response `200`：[User](#user)（`avatar_url` 已更新为新地址）

---

## NPC `/npcs`

### 搜索 NPC
`GET /npcs/search?q={keyword}`  **需要登录**

按名称模糊匹配，仅返回已上线（`is_published=true`）的 NPC。

| Query 参数 | 类型 | 说明 |
|------------|------|------|
| `q` | string（必填，最少 1 字符） | 搜索关键词 |

Response `200`：`NPC[]`，最多 20 条

---

### 获取 NPC 详情
`GET /npcs/{npc_id}`  **需要登录**

Response `200`：[NPC](#npc)

| 错误码 | 说明 |
|--------|------|
| `404` | NPC 不存在 |

---

## 好友（用户-NPC 关系）`/friends`

用户添加 NPC 后，双方立即建立关系（`status=accepted`），同时自动创建会话，无需审批流程。

### 添加 NPC
`POST /friends/{npc_id}`  **需要登录**

Response `201`：
```json
{
  "id": "uuid",
  "user_id": "uuid",
  "npc_id": "uuid",
  "status": "accepted",
  "created_at": "datetime"
}
```

副作用：自动为该用户创建与此 NPC 的会话（可在 `/conversations` 中查到）。

| 错误码 | 说明 |
|--------|------|
| `404` | NPC 不存在或未上线 |
| `409` | 已添加过该 NPC |

---

### 获取已添加的 NPC 列表
`GET /friends`  **需要登录**

Response `200`：
```json
[
  {
    "friendship_id": "uuid",
    "npc": { /* NPC */ },
    "created_at": "datetime"
  }
]
```

---

## 会话 `/conversations`

### 获取会话列表
`GET /conversations`  **需要登录**

按最后消息时间倒序排列，没有消息的会话排在末尾。

Response `200`：
```json
[
  {
    "id": "uuid",
    "thread_id": "string",
    "target": {
      "id": "uuid",
      "name": "string",
      "avatar_url": "string | null",
      "target_type": "npc"
    },
    "last_message": { /* Message | null */ },
    "unread_count": 0,
    "last_message_at": "datetime | null",
    "created_at": "datetime"
  }
]
```

---

### 获取消息记录
`GET /conversations/{conversation_id}/messages`  **需要登录**

结果按时间**倒序**返回（最新消息在前）。

| Query 参数 | 类型 | 默认值 | 说明 |
|------------|------|--------|------|
| `limit` | int | `50` | 每页条数，最大 `100` |
| `before_id` | uuid | — | 游标翻页：返回该消息之前的记录 |

Response `200`：`Message[]`

> 翻页：将当前页最后一条的 `id` 作为下一次请求的 `before_id`。

| 错误码 | 说明 |
|--------|------|
| `404` | 会话不存在或不属于当前用户 |

---

### 标记已读
`PATCH /conversations/{conversation_id}/read`  **需要登录**

将该会话所有未读消息标为已读，`unread_count` 清零。

Response `200`：
```json
{ "message": "Marked as read" }
```

| 错误码 | 说明 |
|--------|------|
| `404` | 会话不存在或不属于当前用户 |

---

## 聊天 `/chat`

### 与 NPC 对话
`POST /chat/npc/{npc_id}`  **需要登录**

向指定 NPC 发送一条消息，NPC 回复由 AI agent 生成。

**上下文构成**（自动处理，无需客户端关心）：
- 最近 20 条历史消息（短期记忆，原样传入对话上下文）
- 窗口外历史的压缩摘要（存于 `Friendship.history_summary`，注入 system prompt）
- Qdrant 向量库中召回的相关长期记忆（用户偏好、关键时刻等）

**压缩 & 记忆提取**：每次对话后在后台异步执行，当超出窗口的消息存在未压缩部分时触发。压缩时同步提取用户侧信息写入向量库，不影响当前请求响应速度。

Path 参数：

| 参数 | 类型 | 说明 |
|------|------|------|
| `npc_id` | uuid | 目标 NPC 的 ID |

Request：
```json
{
  "message": "string"
}
```

Response `200`：
```json
{
  "message_id": "uuid",
  "content": "string"
}
```

`message_id` 为本次 NPC 回复在 `messages` 表中的 ID，可通过会话接口查询完整上下文。

| 错误码 | 说明 |
|--------|------|
| `403` | 未添加该 NPC（需先调用 `POST /friends/{npc_id}`） |
| `404` | NPC 不存在 |

---

## 附录

### content_type 枚举

| 值 | 说明 |
|----|------|
| `text` | 普通文字消息 |
| `image` | 图片，`content` 为 S3 public URL |
| `audio` | 语音，`content` 为 S3 public URL |
| `system` | 系统消息，`meta` 携带业务数据 |

### sender_type 枚举

| 值 | 说明 |
|----|------|
| `user` | 真实用户发送 |
| `npc` | NPC 发送 |
| `system` | 系统自动生成 |
