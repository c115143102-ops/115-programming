# 115-programming
2026/10/6

## Tetris 網頁內建 AI

[`game bot/tetris_bot_simple.py`](game%20bot/tetris_bot_simple.py) 會使用 Python 標準函式庫，在 Windows 上啟動 Chrome 或 Edge、開啟 Tetris 網頁並啟用遊戲內建 AI，不需要安裝套件或設定螢幕座標。

```powershell
conda run -n iem_python python "game bot\tetris_bot_simple.py"
```

請先確認已安裝 Chrome 或 Edge，且網路可以連線至 `play.tetris.com`。程式會啟用 Hold，並使用多方塊搜尋評估目前落點及後續兩塊；實際計分倍率設為 60 萬，可能影響網站排行榜。遊戲右上角會顯示 2 分鐘倒數和完整分數，時間到時也會在終端機回報分數，但遊戲會繼續。遊戲前期速度為 1.5 倍，第 6 級起會自動降至正常速度並加快 AI 動作。速度與搜尋深度可在程式常數中調整。程式會使用獨立的暫存瀏覽器設定；按 `Ctrl+C` 停止時，會關閉程式啟動的瀏覽器並清除暫存資料。若網站更新遊戲介面，內建 AI 的偵測或策略設定可能需要跟著調整。

## Chrome 小恐龍自動跳躍

使用 `game bot/dino_auto.py` 偵測指定螢幕座標的像素顏色，並在偵測到障礙物時按下空白鍵。

1. 若尚未安裝 PyAutoGUI，執行：

   ```powershell
   conda run -n iem_python python -m pip install pyautogui
   ```

2. 開啟 Chrome 小恐龍遊戲，讓遊戲視窗保持可見。
3. 在終端機執行：

   ```powershell
   conda run -n iem_python python "game bot\dino_auto.py"
   ```

程式預設偵測座標 `(1220, 414)`，目標色為 `(83, 83, 83)`，並允許每個 RGB 色彩通道有 12 的誤差。若未觸發，請依遊戲視窗位置調整 [dino_auto.py](game%20bot/dino_auto.py) 中的 `SAMPLE_POINT` 和 `TARGET_COLOR`。按 `Ctrl+C` 可停止；將滑鼠移到螢幕左上角也會觸發 PyAutoGUI 的安全停止機制。

## 人體骨架偵測（Streamlit）

[`mediapipe example/bodydetect.py`](mediapipe%20example/bodydetect.py) 使用新版 MediaPipe Tasks Pose Landmarker 偵測圖片中的人體。上傳圖片後，頁面會左右並排顯示原圖與骨架疊圖。首次執行時會自動從 MediaPipe 官方模型庫下載模型，並儲存在使用者目錄的 `.cache/mediapipe` 資料夾。

1. 安裝依賴套件：

   ```powershell
   conda run -n iem_python python -m pip install -r requirements.txt
   ```

2. 啟動網頁程式：

   ```powershell
   conda run -n iem_python python -m streamlit run "mediapipe example/bodydetect.py"
   ```

3. 在瀏覽器開啟 Streamlit 顯示的網址（通常是 `http://localhost:8501`），按「載入圖片」選擇圖片。
