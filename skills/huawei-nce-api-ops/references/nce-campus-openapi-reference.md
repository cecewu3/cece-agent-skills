# 华为 iMaster NCE-Campus 北向 RESTful OpenAPI 参考手册

本参考列出原作者记录的 NCE-Campus 认证和两项只读接口，适用性依实际控制器版本及授权而定。

---

## 1. 认证与 Token 机制（已核验）
- **默认端口**：`18002`（HTTPS 北向统一入口）
- **获取 Token 端点**：`POST https://{nce-ip}:18002/controller/v2/tokens`
- **请求头**：
  ```http
  Content-Type: application/json
  Accept: application/json
  Accept-Language: en_US
  ```
- **请求体**：
  ```json
  {
    "userName": "<third_party_openapi_user>",
    "password": "<password>"
  }
  ```
- **响应提取**：读取 `data.token_id`，后续所有业务请求在 Header 中携带 **`X-ACCESS-TOKEN: <token_id>`**。

---

## 2. 已核验核心只读端点

| 功能 | 方法与路径 | 分页参数 |
| --- | --- | --- |
| 查询纳管站点清单 | `GET /controller/campus/v3/sites` | `pageIndex`（从 0 起）& `pageSize` |
| 查询纳管设备清单 | `GET /controller/campus/v3/devices` | `pageIndex`（从 0 起）& `pageSize` |

---

## 3. 响应封装与排障速查
- NCE-Campus 标准 JSON 响应通常包含 `errcode`（`"0"` 表示成功）、`errmsg` 与 `data`；
- **常见错误**：
  - `HTTP 401` / Token 失效：确认账号类型为 `Third-Party` 且具备 `Open API Operator` 角色，确认密码未过期或被锁定；
  - `HTTP 403`：账号缺少对应接口权限或来源 IP 不在 NCE 北向白名单内；
  - `CERTIFICATE_VERIFY_FAILED`：核对控制器域名、证书链与来自可信管理员的企业 CA 文件。
  - `HTTP 404`：核对该版本支持的固定清单接口；无法确认时改用授权导出。
