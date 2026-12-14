# VPS 維護

## 目前配置

- API：`https://to.puffria.com:8443`
- 程式：`/opt/campus_task/backend`
- Python 環境：`/opt/campus_task/venv`
- 系統服務：`campus-task-api.service`
- 系統帳號：`campus-task`，不能互動登入。
- 設定：`/etc/campus_task/api.env`，只有 root 可讀。
- HTTPS 憑證副本：`/etc/campus_task/tls/`，僅 root 與服務群組可讀。
- 正式資料庫：`campus_task`，帳號 `campus_task_api@127.0.0.1`。
- 測試資料庫：`campus_task_test`，帳號 `campus_task_test@127.0.0.1`。

兩個資料庫帳號只擁有各自資料庫權限，MariaDB 繼續只監聽本機。遊戲使用的資料庫、服務、443 與 9443 埠沒有改動。

服務設定使用 1 核心 CPU 配額、768 MB 記憶體上限及最多 10 條資料庫帳號連線。相依套件安裝在專題虛擬環境。

## 查看狀態與更新

在 VPS 上執行：

```sh
systemctl status campus-task-api --no-pager
journalctl -u campus-task-api -n 50 --no-pager
```

健康檢查：`https://to.puffria.com:8443/health`，成功時回傳 `{"status":"ok"}`。

將更新後的 `backend/app`、`backend/requirements.txt` 和 `deploy` 複製到專題目錄。環境檔另外管理，不打包到公開原始碼。

```sh
/opt/campus_task/venv/bin/pip install -r /opt/campus_task/backend/requirements.txt
systemctl restart campus-task-api
```

目前以建立初始資料表為主；日後變更既有資料表結構時需另外準備 migration，不會自動刪表重建。

## 憑證與備份

使用既有 `to.puffria.com` 憑證的副本。新增的 `/etc/letsencrypt/renewal-hooks/deploy/campus-task-api.sh` 在該憑證續期時更新副本並重新啟動專題 API；既有遊戲續期設定沒有修改。

搬家或移除前，使用 root 的 MariaDB socket 認證備份 `campus_task`。備份包含使用者資料與憑證雜湊，不放 GitHub。

## 學期結束後移除

先匯出資料並確認不再需要線上 API，再依序處理：

1. 停止並停用 `campus-task-api`，移除它的 systemd 服務檔後執行 `systemctl daemon-reload`。
2. 移除專題新增的 8443 防火牆規則和 `campus-task-api.sh` 憑證續期掛鉤。
3. 刪除 `campus_task`、`campus_task_test` 資料庫及這兩個專用資料庫帳號。
4. 確認絕對路徑後，移除 `/opt/campus_task`、`/etc/campus_task` 和 `campus-task` 系統帳號。
5. 清空 GitHub 的 `VITE_API_URL` 變數，重新執行 Pages workflow，即可回到單機展示版。

不要刪除共用 MariaDB、既有憑證、遊戲檔案或遊戲服務。
