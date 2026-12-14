# 後端

Python 3.12 以上，使用 FastAPI、SQLAlchemy、PyMySQL 與 MariaDB。密碼使用 Argon2 雜湊；登入憑證為隨機字串，資料庫只儲存其雜湊值。

## 本機啟動（Windows）

```powershell
py -3 -m venv .venv-win
.\.venv-win\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
Copy-Item backend/.env.example backend/.env
```

修改 `backend/.env`，填入自己本機的 MariaDB 專題資料庫與專用帳號，再執行：

```powershell
.\.venv-win\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

API 文件：http://127.0.0.1:8000/docs

啟動時只在指定資料庫建立缺少的資料表。環境檔、虛擬環境及密碼都不提交到 GitHub。

## API

| 方法 | 路徑 | 用途 |
| --- | --- | --- |
| GET | `/health` | 資料庫連線狀態 |
| POST | `/auth/register`、`/auth/login`、`/auth/logout` | 帳號操作 |
| GET | `/me` | 登入者資料 |
| GET / POST | `/tasks` | 任務列表／發布 |
| POST | `/tasks/{id}/accept` | 接單 |
| GET | `/me/assignments`、`/me/applicants` | 我接的任務／我發布任務的接單者 |
| POST | `/assignments/{id}/start` | 接單者定位打卡／開始線上任務 |
| POST | `/assignments/{id}/submit` | 接單者提交完成說明 |
| POST | `/assignments/{id}/approve` | 發案者驗收 |
| POST | `/assignments/{id}/reviews` | 雙方各自評價一次 |

需要登入的請求帶 `Authorization: Bearer <token>`。開始與完成時間由伺服器記錄；成果通過驗收後才能評價。

## 定位打卡

實體任務的 `/assignments/{id}/start` 需帶入 `latitude`、`longitude`、`accuracy`（公尺）及 `capturedAt`（Unix 秒）。後端檢查位置範圍、有限數值、定位精度與時間；只接受 2 分鐘內、最多超前 15 秒的定位資料。距離上限為 150 公尺，誤差上限為 100 公尺。線上任務可不帶本文。

成功時在新增的 `check_ins` 表記錄方式、距離、精度與伺服器時間，不保存經緯度。舊任務的開始紀錄保持原樣，不會補成已定位。失敗不會改變任務狀態。

## 測試

另外建立名為 `campus_task_test` 的空資料庫與測試專用帳號，將連線寫進 `backend/.env.test`。

```powershell
.\.venv-win\Scripts\python.exe -m pytest backend/tests -q
```

測試會清空測試資料庫中的資料；測試程式會拒絕連到其他資料庫名稱。不要讓測試帳號取得正式資料庫權限。
