# 2026-12-03 每月維護 · v1.7.7

## 起始狀態與發布範圍

本次 automation-2 於台北時間 07:00 執行。主 repo 為 `E:\股票預測\stock_predictor`、master、指定 origin，起始 HEAD 與遠端均 `c94c7a4d96bfe4abdab47e88db4958dd42cbe5f9`，工作樹乾淨，已閱讀現況、11 月日誌、適用 AGENTS 及共用 HANDOFF。

網站 `E:\小黑的網頁\littleblackmann.github.io-main` 為 main，HEAD 與 origin/main 均 `5f7d0ef15ce3b1ca697263692d3d48e028abb538`，但起始即有未提交的 `DEVLOG.md`（11 月其他作品紀錄）。依本次排程明確守門，保留原狀，停止網站改稿、commit/push／部署／本機同步，不會把他人的日誌混進本次提交。原檔 SHA-256 `9eeb30bb80f08a5517e86c5d621f87ff4cc75404ad16398632979a14375da2a2`。此限制不影響獨立的軟體檢核、修復與 Release；第四步不可宣稱完成。

## 程式檢核與可重現修復

- 基線 106 項測試通過。量化 LightGBM、1／3／5 原始交易日標籤、隔離校準、15:00 完整日線、不可改寫的舊預測、資源限額及下載復原行為維持原設定。
- 直接查詢 [TWSE 官方開休市頁](https://www.twse.com.tw/zh/trading/holiday.html) 與其年度 API，證實原 `queryYear` 參數被忽略：要求 2026 與 2027 都回傳 2027 年資料。官方頁面表單實際使用 `date`；改以 `date=YYYY0101` 查指定年，並拒絕把其他年份的回應當成所求年份。
- 部分年度失敗時，原程式只要有任一年資料就寫成完整新快取，可能把 2027/01/01 誤認為交易日，已用隔離 fixture 重現。現在要求本年及次年齊全才視為有效快取，部分失敗採備援、合併成功的官方資料與既有歷史資料；全部失敗不覆寫原檔，未知目標年份明確停止而不猜測平日可交易。
- 原程式標示使用 exchange_calendars 備援，但專案 requirements 與既有 venv 缺少此套件；其預設日期範圍也到不了次年年底。加入經測的 4.13.4，備援明確設定完整兩年與端點緩衝，避免超界。僅在本專案 venv 新增 exchange_calendars／pyluach／toolz／korean_lunar_calendar 四個小型套件；pip dry-run 確認未升級既有 NumPy／pandas 等套件，pip check 通過，沒有全域安裝或 Windows 設定變更。
- UI 原先用「明天是否休市」擋住整個分析，導致週五盤前或部分週末無法分析有效的下一交易日。移除這個日曆日守門，統一交由既有 engine 按最新完整收盤與交易日曆選目標；保留行情過期／缺漏拒絕及付費搜尋限制。
- 更新後 117 項 unittest 通過，包含年度參數、錯年拒絕、快取年份／時鐘、真實備援跨年、雙來源失敗保留、未知年度拒絕、歷史年度保存、UI 入口與精選模型 JSON/tools 合約等回歸。所有檔案與設定在隔離 AppData；未動真實 Key、自選股、模型快取與預測紀錄。

## OpenRouter 模型追蹤

官方來源為匿名 [Models API](https://openrouter.ai/api/v1/models)、[模型文件](https://openrouter.ai/docs/api/api-reference/models/list-all-models-and-their-properties)、[搜尋文件](https://openrouter.ai/docs/guides/features/server-tools/web-search)。公開 metadata 不使用 Authorization，不執行推理或付費搜尋。

- 內建 11/03 清單 359 個文字模型，本次 352 個；新增 39、移除 46，94 個原有模型資訊有變更。原 14 個精選仍存在，更新其公開價格／能力；原選擇與預設模型保持不變。
- 精選增至 17，加入明確固定 ID 的 GPT-6.2 Sol、Gemini 4 Hydrogen、Qwen4 Max，公開資料均支援 response_format 與 tools。基本輸入／輸出每百萬 tokens 分別 US$2／10、1.5／7.5、1.425／4.275；仍以供應商實際計費與分級說明為準。
- 新增模型依公開文字／JSON／tools 能力及成本列入可選項，沒有專用 Key／預算，未做付費品質或延遲測試，不能宣稱提升勝率。可變的 latest 別名與高成本 Pro 模式不提升為精選；使用者已選模型不會被替換。
- Perplexity 目前的 engine、max_uses／max_tool_calls、server_tool_use_details 回報及 US$0.005／搜尋費率仍符合官方文件；既有新舊回報相容測試通過，不更改搜尋與量化機率界線。

## 建置、GitHub 與本機同步狀態

- 最終完整包 348,611,521 bytes、4,977 個檔案校驗／解壓一致，SHA-256 `4b1fb92e8407d3dc6c3f62fab2609dcb8ec80e4029373ef64670be1f90c64d38`。沒有私人設定、真實 Key、預測紀錄或模型快取。
- ZIP 解出的 EXE 22 個內嵌模組與 source 相符，包內模組再跑全套 117 項測試通過。Windows EXE 診斷 exit 0，1.7.7／352 模型／3 期限／14 紀錄欄正常；實際打包的日曆備援 ready，跨年第一個交易日回報 2027/01/04，證實新增依賴也在成品內可運作。
- 隔離 v1.6.2 格式設定、假 Key、未列目錄模型、自選股、舊 CSV／備份及本機模型目錄 bytes 保留，新版內建清單優先於舊快取；原 v1.6.2 更新器以本機完整 ZIP 串流完成下載、解壓與更新批次檔準備，4,977 檔皆相符，安裝／重啟程序有 mock。
- 實際行情 smoke 0050 至 12/02，目標 12/03、12/07、12/09；未呼叫新聞 AI。已在軟體 ignored 驗證目錄擷取 v1.7.7 真實行情與空白 Key 設定畫面（680／520 寬度、17 精選、原示範模型選擇保留），沒有寫入或發布網站圖片。
- Source `da89f9a704c2792f945382fd79bd6e25b0efb369` 已推至指定 origin/master；發布前重新 fetch，HEAD 與 remote 一致、工作樹乾淨。先建立 draft Release `467030065`，上傳 ZIP／SHA256SUMS，實際下載完整 348,611,521 bytes 的 draft ZIP，SHA-256 與已驗證本機成品及 GitHub digest 一致，下載的校驗檔 bytes 亦與本機一致，才於台北時間 12/03 07:29:30 將 [v1.7.7](https://github.com/littleblackmann/stock-predictor/releases/tag/v1.7.7) 公開為 latest。Release target 固定為上述已測 source commit；後續交付紀錄另以文件提交收尾。
- 公開後匿名 latest 回傳 1.7.7／正確 target、大小、digest；v1.5.5、1.6.0、1.6.1、1.6.2、1.7.1～1.7.6 共 10 個舊更新器皆辨識 1.7.7 並選中正式完整包網址。實際 CDN 首段及非零位移 Range 皆回應 206、Content-Range 正確，下載 bytes 與本機相符。已完整重抓 draft 資產，公開後未再重抓整個 ZIP；沒有操作媽媽電腦上的實際安裝／重啟。
- 網站步驟受起始未提交日誌阻擋。收尾再次核對 `E:\小黑的網頁\littleblackmann.github.io-main`：main、指定 origin、本機 HEAD 與實際 remote HEAD 均 `5f7d0ef15ce3b1ca697263692d3d48e028abb538`；唯一 dirty 檔仍為原有 `DEVLOG.md`，SHA-256 與首節完全相同。本次沒有網站新 commit／push／部署，也未執行網站本機同步。既有股票頁靜態說明／備援版本仍為 v1.7.6，動態 latest 下載不等同本次網站改稿與同步驗收。第四步未完成，待本人處理原修改後再續做。
