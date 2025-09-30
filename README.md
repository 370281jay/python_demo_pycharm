# README

## python_demo_pycharm

This project needs to use `Python 3.8` environment, and idea is pycharm.

Result:

<!-- ```shell
Print: received complete data in TF frame format(hex):  b'0100010004fffffb01020000fc'
Print: TF frame received and parsed successfully.
Print: send complete data in TF frame format(hex):  b'01000100020300fea00a55'
``` -->

## Backend 服务

项目新增 `backend/` 目录，使用 **FastAPI + SQLAlchemy + MySQL** 保存 TinyFrame 解析出的帧数据。

### 依赖安装

```powershell
python -m pip install fastapi uvicorn sqlalchemy pymysql pydantic pydantic-settings
```

### 初始化数据库

1. 修改 `backend/config.py` 中的 MySQL 连接配置或通过环境变量 `TF_MYSQL_HOST`、`TF_MYSQL_USER` 等覆盖。
2. 在 MySQL 中执行 `backend/schema.sql` 创建 `tf_frames` 表。

```sql
SOURCE backend/schema.sql;
```

### 启动后端

```powershell
uvicorn backend.main:app --reload
```

启动后访问 `http://127.0.0.1:8000/docs` 可查看 API 文档。

### 接口示例

- `POST /frames/`：写入 TinyFrame 帧数据或直接写入生命体征指标，字段均为可选。

请求体示例（生命体征）：

```json
{
	"raw_hex": "AA55011044040000C3000000000D0A",
	"presence": 1,
	"respiration_bpm": 16,
	"heart_rate_bpm": 68,
	"distance_min_cm": 60,
	"distance_max_cm": 75,
	"motion_level": 0,
	"amplitude": 195,
	"reserved": "00000000"
}
```

请求体示例（TinyFrame 原始载荷）：

```json
{
	"frame_id": 1,
	"frame_type": 65535,
	"header_checksum": 251,
	"payload_checksum": 252,
	"payload": [1, 2, 0, 0]
}
```

响应包含存储后的全部字段，以及数据库记录 `id`、`created_at` 和 `source` 信息。

- `GET /frames/latest?limit=20`：按时间倒序返回最新的帧数据列表，支持查询生命体征指标。

