# 校內派工 Campus Task

Vue 3 前端、FastAPI 後端，資料庫使用 MariaDB。

網頁：https://william32113.github.io/campus-task/

## 使用方式

1. 點右上角帳號，註冊專題測試帳號。
2. 發布任務，設定內容、時間、地點、報酬及人數。
3. 另一個帳號接單後，在「我的任務」開始任務並提交完成說明。
4. 發案者到「我發布的」查看成果、確認驗收，再由雙方評價。

任務資料由伺服器共用，列表每 15 秒更新，也可以手動重新整理。登入狀態保留在目前分頁，約 12 小時後需重新登入。

## 本機啟動

前端需要 Node.js 22.12 以上，建議使用 Node.js 24。

```sh
npm install
npm run dev
```

開啟終端機顯示的網址，路徑為 `/campus-task/`。

未設定 `VITE_API_URL` 時使用單機展示模式，資料存在瀏覽器；要使用後端，建立 `.env.development.local`：

```dotenv
VITE_API_URL=http://127.0.0.1:8000
```

後端環境與啟動方式見 [backend/README.md](./backend/README.md)。

## 功能

- 手機與電腦版排版，手機提供底部導覽。
- 任務搜尋、分類、地點、時間、急件與服務時數篩選。
- 帳號註冊、登入、登出。
- 發布、接單、開始任務、提交成果、發案者驗收、雙向評價。
- 實體任務一次定位打卡，線上任務免定位。
- 名額檢查、禁止接自己的任務、禁止重複接單與越權驗收。
- 已完成任務的服務紀錄、約定報酬總額及 CSV 匯出。
- 二手商品預約，商品售價不計入接案收入。

目前沒有校方 M365 認證、金流和 AI 推薦。服務時數與 CSV 不是正式校方證明。「套用文案範本」使用固定範本。

## 定位打卡

實體任務按下「到點打卡」時，瀏覽器會要求位置權限。距離任務地點 150 公尺內、定位誤差不超過 100 公尺才可開始。定位失敗、精度不足或離地點太遠時可重試；線上任務不要求定位。

只保存通過後的距離、精度及伺服器時間，不保存原始經緯度，也不持續追蹤。此功能使用裝置回報位置，可能有誤差或遭偽造，不能作為到場的唯一證明。

校園建築位置來自 [OpenStreetMap](https://www.openstreetmap.org/copyright)，各點來源記錄在 [geolocation.py](./backend/app/geolocation.py)。

## 程式結構

- [src/App.vue](./src/App.vue)：版面、頁面切換與操作流程。
- [src/components/TaskCard.vue](./src/components/TaskCard.vue)：任務卡片。
- [src/components/PublishTaskForm.vue](./src/components/PublishTaskForm.vue)：發布表單。
- [src/components/LoginForm.vue](./src/components/LoginForm.vue)：註冊與登入表單。
- [src/services/api.js](./src/services/api.js)：API 請求與分頁登入狀態。
- [src/style.css](./src/style.css)：共用樣式與響應式版面。
- [src/mobile.css](./src/mobile.css)：手機版排版、表單及觸控區域。
- [src/components/MobileNavigation.vue](./src/components/MobileNavigation.vue)：手機底部導覽。
- [backend/app/](./backend/app/)：API、資料表、欄位驗證與資料庫連線。
- [backend/tests/](./backend/tests/)：跨帳號流程、權限、名額競爭與登入測試。
- [deploy/](./deploy/)：發布設定說明。

## 發布

推送至 `main` 後，GitHub Actions 會自動更新 Pages。GitHub 儲存庫變數 `VITE_API_URL` 決定前端使用的 API 網址；變數留空時發布單機展示版。

發布設定見 [deploy/README.md](./deploy/README.md)。

密碼與資料庫連線放在未追蹤的環境檔，不能提交到 Git。前端的 `VITE_` 變數會公開，只能放 API 網址等公開資訊。
