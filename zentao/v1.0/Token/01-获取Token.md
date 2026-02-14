# 获取Token

`POST` `/tokens&nbsp;`

## 获取Token

### 请求URL

https://xxx.com/api.php/v1/tokens
### 请求体

| 名称 | 类型 | 必填 | 描述 |
| --- | --- | --- | --- |
| account | string | 是 | 登录名 |
| password | string | 是 | 密码 |

### 请求示例

```json
{"account": "admin", "password": "123456"}
```

### 请求响应

| 名称 | 类型 | 必填 | 描述 |
| --- | --- | --- | --- |
| token | string | 否 |

### 响应示例

```json
{
    "token": "cuejkiesahl9k1j8be5bv5lndo"
}
```