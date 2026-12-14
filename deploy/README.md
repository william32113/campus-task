# 發布設定

前端使用 GitHub Pages，推送至 `main` 後由 GitHub Actions 自動建置並更新網頁。

## 查看發布結果

到儲存庫的 **Actions** 頁面查看最新一次執行結果。完成後即可開啟網頁確認更新。

## API 連線

在儲存庫的 **Settings → Secrets and variables → Actions → Variables** 設定 `VITE_API_URL`，填入 API 網址。

- 有設定網址：使用後端共用資料。
- 未設定網址：使用單機展示模式，資料存在各自的瀏覽器。

變更這個變數後，需要重新執行發布流程才會生效。

`VITE_` 變數會包含在前端程式中，只能放公開資訊。資料庫密碼、登入金鑰等設定不能放在這裡。

本機開發與後端啟動方式見 [專案說明](../README.md) 和 [後端說明](../backend/README.md)。
