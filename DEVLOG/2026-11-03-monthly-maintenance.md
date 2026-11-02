# 2026-11-03 每月維護 · v1.7.6

## 排程及範圍

本次由 automation-2 於 2026/11/03 07:00（台北時間）觸發。使用者已確認本次維持 07:00 執行；沒有修改 Codex 排程、Windows 排程、電源或開機設定。先驗證主 repository 為 master／指定 origin，網站為 main／指定 origin，兩者工作樹乾淨，並讀取 PROJECT_STATUS、最新日誌與 HANDOFF。

## 程式檢核

- v1.7.5 基線 91 項測試通過。檢查 1／3／5 交易日原始日線標籤、隔離校準及時間分段、15:00 完整資料判定、實績回填與舊版隔離；機率與門檻不變。
- 加入美股隔夜與跨市場 prefix 測試，確認美股當日收盤不出現在同日台股特徵、加入未來資料不改寫過去特徵。沒有更換預測演算法或宣稱命中率提高。
- 發現可重現的目錄升級問題：`load_catalog()` 永遠優先使用本機快取，即使內建清單較新仍被舊快取遮蔽，升版後新增模型和更新費用無法自然生效。改為比較 timezone-aware 更新時間，採用較新清單；較新的手動刷新仍優先，讀取不改寫使用者檔案。
- 修復異常 JSON 型別／無效目錄造成設定頁崩潰，拒絕 NaN／Infinity／負費用；保留原快取，失敗時可讀取有效內建目錄。範圍限模型目錄，沒有動真實 Key、模型選擇、自選股、預測紀錄或模型快取。

## OpenRouter 模型追蹤

官方來源：[公開 Models API](https://openrouter.ai/api/v1/models)、[Models API 文件](https://openrouter.ai/docs/api/api-reference/models/list-all-models-and-their-properties)、[Perplexity server tool 文件](https://openrouter.ai/docs/guides/features/server-tools/web-search)。匿名取得公開資料，沒有 Authorization，也沒有呼叫推理／付費搜尋。

- 內建舊清單為 10/04 的 373 個文字模型；11/03 取得 359 個，新增 30、移除 44，另 91 個原有模型的價格／名稱／上下文／能力資料有變動。這是公開目錄變化，不是使用者帳號可用性保證。
- 精選由 11 增為 14，新增 GPT-6.1 Terra、Claude Haiku 5.5、MiniMax M3.1 Flash，均列出 JSON 與 tools 能力；原精選仍存在，原預設與使用者選擇不改。
- Terra 公開基本文字費率 US$1／5 每百萬 tokens；Haiku 5.5 US$0.1／0.5，含長上下文分級；MiniMax M3.1 Flash US$0.075／0.3，含分時費率。費用說明新增分級提示，沒有把最低費率承諾為固定帳單。
- 綜合公開定位、文字／JSON／tools 能力及價格列為可評估替代選項。沒有專用測試 Key／預算，因此只用 metadata 和離線 HTTP fixtures 驗證請求，不宣稱繁中財經品質、速度或 Perplexity 真實工具呼叫已實測；高成本 Pro 模式未提升為精選。
- Perplexity `openrouter:web_search`、`engine=perplexity`、`max_uses` 與 `max_tool_calls` 仍符合官方文件，保留現行搜尋與量化機率的界線。
- 官方現行用量欄位為 `usage.server_tool_use_details.web_search_requests`，舊程式只讀 `server_tool_use`，會漏掉搜尋次數，也無法拒絕新版回報的 0 次搜尋。補上新欄位並保留舊格式，新格式優先；3 項真實 OpenAI SDK／離線 MockTransport 回歸確認正數回報與 0 次拒絕、避免把帶引用但沒搜尋的回應當成近期新聞。沒有增加付費呼叫或調整搜尋上限。首份未發布草稿因此重新建置與驗證，正式舊版資產不更動。

## 驗證與發布狀態

- 更新後 106 項 unittest 通過，含 10 項目錄復原與模型／Key 保留測試、2 項跨市場因果性檢查、3 項新版搜尋用量回報測試。所有測試使用隔離 AppData，不使用媽媽的 Key。
- 最終完整包解出的 EXE 內嵌模組再跑全套 106 項測試通過；21 個內嵌模組與 source bytecode 相符。Windows 原生 EXE 診斷 exit 0，版本 1.7.6、359 個模型、3 個預測期間與 14 個紀錄欄位。新用量欄位的 3 個案例對第一次草稿 source 46cab0e 均能重現失敗，修復後通過。
- 最終完整 ZIP 351,010,659 bytes、4,964 個檔案全部校驗／解壓一致，SHA-256 `bd67ab40837c2cb871714ba2e9d1ada5a34995e6e4f7e86197f899259e214768`。包內不含私人設定／Key／紀錄／模型快取。build.py 重打同版會保留原目錄、建立時間戳目錄，本次驗證直接使用完整包解出的 EXE，避免讀到第一次草稿的舊路徑。
- 隔離 v1.6.2 格式設定、假 Key、停用自選模型、自選股及舊紀錄備份保留；10/04 舊模型快取的原始 bytes 不變，升版後優先讀取 11/03 新目錄。包內公開模型 JSON 與 source 一致。
- 實際 0050 行情至 11/02，1／3／5 交易日目標為 11/03、11/05、11/09；未呼叫新聞 AI。這只是行情與日期 smoke check，不是預測品質證明。
- 新設定圖以空白 Key、原示範選擇 Sol 擷取，680／520 寬度及新增選項、費率提示正常。本機網站六種寬度、所有圖片（含既有頁尾 lazy image）、下載兩按鈕、lightbox／Escape 通過，無溢出或 JS 錯誤；驗證使用已安裝 Chrome，未安裝額外瀏覽器。
- 原 v1.6.2 更新器以本機完整 ZIP 串流驗證下載、解壓、產生更新批次檔，全 4,964 個清單檔案相符；安裝／重啟程序有 mock，沒有操作媽媽電腦。
- Source 與版本控管：`46cab0e6620a13df63ef18cb81bdafde61d85dd5` 更新目錄／清單復原；`00fb022ef848207007acc9993abb98a20ece2950` 補齊新用量回報及最終 manifest，均已推送 master。公開 [v1.7.6 Release](https://github.com/littleblackmann/stock-predictor/releases/tag/v1.7.6) id `432071275`、target `00fb022ef848207007acc9993abb98a20ece2950`，已發布為 latest。
- 最終上傳完整包與 SHA256SUMS 都為 uploaded；GitHub 回報大小及 SHA-256 與上述最終產物相符。首次草稿資產僅在仍為 draft 時替換，沒有改動 v1.7.5 或任何既有正式資產。
- v1.5.5／1.6.0／1.6.1／1.6.2／1.7.1／1.7.2／1.7.3／1.7.4／1.7.5 實際公開 latest 檢查均找到 v1.7.6 完整包。公開 CDN 前 1 MiB 與後續 Range 區段都回應 206 且內容與本機相同；沒有重複整份公開 ZIP 下載，媽媽電腦實際安裝／重啟未操作。
- 網站 main `62822b6d2b68cf00273adb39f22ae82dbea67e4b` 已推送，更新限專案說明／下載／兩張實際圖／sitemap／網站 DEVLOG；保留原 SEO 與共用頁尾。Pages run `41546364060` 成功，公開 HTML、下載腳本、sitemap、兩張新圖均 HTTP 200，文字正規化／圖片 SHA-256 與本機相符。
- 公開 Chrome 320／375／520／768／1280／1440 六種寬度無溢出、壞圖、比例變形或 JS 錯誤，兩個下載按鈕皆指向 v1.7.6 完整包；圖片放大／Escape 正常。模型圖 SHA-256 `12dc9021b55ae1dd99eab391fe58fb8ec7bfa23d60cdcfa7c61d947a9d00151b`，行情圖 `2f406068e59e22fdd4fd7f44330307ca482dfe699167c189b66edec439eae89c`。
- 本機同步必需步驟已完成：`E:\小黑的網頁\littleblackmann.github.io-main` 位於 main、工作樹乾淨，本機 HEAD 與實際 origin/main 都為 `62822b6d2b68cf00273adb39f22ae82dbea67e4b`，相關公開檔案一致。主 repository source Push、正式 Release、網站部署與 E 槽同步分別驗證完成。
- 本次只更新專案與其公開網站，沒有操作媽媽電腦、使用真實 Key 付費推理或改動本機排程／電源。後續模型品質或媽媽的實際升級需在其使用環境確認；本次維護完成不等於已證明預測勝率提升。
