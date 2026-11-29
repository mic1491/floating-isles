# 星星大冒險：給接手的 AI（和人）的說明

給國中生與小朋友玩的原創 2.5D 網頁平台遊戲。整個遊戲就是一個 `index.html`，
**離線也能玩**：Three.js r128、圖片、模型、劇情、音樂全部包在檔案裡。
不要加入需要連網才能載入的東西（CDN、網路字型、外部圖片）。

## 開工前一定要知道

1. **不要整個讀進 `index.html`。** 檔案約 2.8 MB，大部分不用讀：
   三行 base64 資料（分別以 `/*BG*/` 背景圖、`/*PACK*/` 3D 角色與敵人、`/*ART*/`
   劇情圖片開頭），以及 `/*THREE*/` 到 `/*/THREE*/` 之間的 Three.js 程式庫。
   讀、搜尋、顯示 diff 時都要避開，或先產生精簡版（約 210 KB）：
   `python3 tools/game.py slim`
2. **程式的一行常常很長。** 不要在一行中間插入 `//` 註解，後半行會整個失效
   （發生過兩次，魔王戰的音效和簡單模式血量因此壞掉）。
3. **改完一定要跑** `python3 tools/game.py check`。
4. **上傳要擁有者開口才做。** 回覆擁有者一律用繁體中文。
5. 只用免費的工具和服務；需要綁信用卡的不要用。

只拿到單一個 `.html`（沒有這個資料夾）也可以改：直接編輯那個檔，一樣避開那些大段資料。

## 檔案

| 路徑 | 內容 |
|---|---|
| `index.html` | 遊戲本體，唯一需要發布的檔 |
| `tools/game.py` | 檢查、精簡版、合併、同步 |
| `blender/story.js` | 劇情程式的副本，內容和 `index.html` 裡的 STORY 區塊相同 |
| `blender/story_assets.py` | 把 `story.js` 和 `art/story/` 圖片重新包進 `index.html` |
| `blender/pack_assets.py` | 把 `models/*.json` 包成 PACK 資料 |
| `blender/` 其他腳本 | 角色、敵人、劇情圖的製作流程（每個檔頭有用法） |
| `music/music.js` | 三首音樂程式的副本，和 MUSIC 區塊相同 |
| `music/audition.html` | 試聽頁，裡面另有一份自己的音樂程式 |
| `art/`、`models/` | 原圖與模型。`models/*_raw.glb` 沒有上傳到 git，只在原製作者電腦上 |

## 想改什麼，去哪裡找

`index.html` 用 `// ================= 區塊名 =================` 分段。行號會變，請搜尋名稱。

| 想改 | 搜尋 |
|---|---|
| 畫面樣式、手機按鈕排列 | 檔案前段的 `<style>`、`#touch` |
| 音效 | `audio` 區塊、`SFX` |
| 音樂（曲子、速度、哪個場景放哪首） | `/*MUSIC*/` 區塊、`SONGS`、`Music`、`levelMusic` |
| 天空、地面、霧的顏色 | `const THEMES` |
| 鍵盤、觸控、手把 | `input`、`gamepad`、`button setup` 區塊 |
| 關卡地形、敵人、道具位置 | `class LB`、`const LEVELS` |
| 藤蔓雲層房間、樹洞水晶洞 | `const SECRETS`、`cloudRoom`、`crystalRoom` |
| 角色能力數值 | `const HEROES` |
| 跑跳手感、攻擊、碰撞 | `physics`、`interactions`、`step` 區塊 |
| 敵人行為、魔王 | `entity updates` 區塊、`function spawn` |
| 鏡頭 | `function updCamera` |
| 地圖、過關與解鎖 | `const MAP`、`MAP_LINKS`、`afterClear` |
| 商店、貼紙 | `const SHOP`、`const STICKERS` |
| 特效（大字、煙火） | `effects pack` 區塊 |
| 劇情台詞、結局 | `/*STORY*/` 區塊：`introPages`、`PRE`、`POST`、`bossTalk`、`finale` |
| 主畫面閒置的片頭動畫（分鏡、秒數、字幕、電腦自動操作） | `title intro` 區塊：`INTRO_SHOTS`、`INTRO_STAGES`、`INTRO_AUTO`。示範中不可寫入存檔 |

## 關卡怎麼寫

座標單位是「格」，x 向右、**y 向上**。每關是 `LEVELS` 裡的一個物件
（`name, theme, w, h, time, build(b)`）。`build` 用這些方法蓋地圖：

- `b.ground(x0,x1,top)` 地面，`b.island(x0,x1,top,thick)` 浮島
- `b.fill(x0,x1,y0,y1,字元)`、`b.set(x,y,字元)`、`b.row(x,y,'B?BPB')`、`b.stairs(x,n,方向)`
- `b.gems(x0,x1,y)`、`b.arc(x,n,y,高)` 放星光
- `b.ent(類型,x,y,選項)` 放物件；`b.room(x0,x1,y0,y1)` 石頭密室

實心方塊是 `SOLID` 這組字元（例如 `#` 地面、`S` 石、`B` 磚、`?` 問號磚）；
另有 `-` 單向平台、`^` 尖刺、`L` 岩漿。物件類型以 `function spawn` 的 `case` 為準：
`start, gem（畫面上叫星光）, medal, slime, hedge, bat, spitter, boss, spring, check,
goal, wind, mplat, fplat, door`。照抄現有關卡的寫法最安全。

**增加關卡不只是在 `LEVELS` 加一項。** 目前寫死了「前四關依序、索引 3 是魔王關、
索引 4 是秘密出口開啟的獎勵關」。要一起看：`MAP`、`MAP_LINKS`、`afterClear`、
`PRE`、`POST`、`SECRETS`。有密室的關卡，主關寬度存在 `mainW`。

## 角色

三位主角（`hoshi` 小星、`luya` 露芽、`ahui` 阿彗）。名字、數值、介紹在 `HEROES`，
外型在 PACK 資料裡。只改玩法不改外型時，不需要碰 `blender/` 和 `models/`。

改關卡、台詞、數值時也要想到**簡單模式**（`G.easy`）。
瀏覽器裡的存檔鍵是 `starhop.*.v1`；改存檔格式要讓舊存檔還讀得進來。

## 精簡版流程（AI 讀不下大檔時）

```bash
python3 tools/game.py slim
```

改 `_slim/index.slim.html`，`@@DATA` 開頭的幾行保留原樣（精簡版不能直接開來玩），然後：

```bash
python3 tools/game.py merge
```

抽出之後如果又直接改過 `index.html`，`merge` 會拒絕，避免蓋掉修改。

## 重複的程式要保持一致

- 在 `index.html` 改了劇情或音樂：`python3 tools/game.py sync`
- 改的是 `blender/story.js` 或劇情圖片：在這個資料夾執行
  `blender/story_assets.py`（需要 Pillow）
- 改的是 `music/music.js`：把整個檔案貼回 `/*MUSIC*/` 和 `/*/MUSIC*/` 之間（沒有腳本）
- 重包角色模型（需要 Python 3）：

```bash
python3 blender/pack_assets.py index.html models/hero3_game.json models/enemies3d.json luya=models/luya_game.json ahui=models/ahui_game.json
```

背景圖（BG）沒有重包腳本，原圖在 `art/backgrounds/`。

## 測試

```bash
python3 tools/game.py check
```

`check` 只抓語法和常見失誤，**不代表玩起來正常**。用瀏覽器打開 `index.html` 實際玩：
選角、進關卡、跳、攻擊、過關、回主畫面再繼續。主控台不應該有錯誤。
手機要看直式和橫式（寬度小於 768 的觸控模擬）。
改到載入相關的地方時，確認開啟遊戲沒有任何對外的網路請求。

自動化測試時，可以在主控台一次跳到第一關開始操作：

```js
startGame(); chooseHero(0); SEL.ct=1; confirmHero(); skipStory();
showMap(0); startFromMap(); skipStory();
G.cardThen&&G.cardThen(); G.cardThen=null; $('#card').classList.add('hidden'); G.state='play';
```

之後用 `step(1/120); syncVisuals(1/120); updCamera(1/120,false)` 推進畫面
（分頁在背景時瀏覽器會放慢動畫）。測試會寫入存檔，先備份 `localStorage`。

## 發布（原專案擁有者用；別人改版請換成自己的 repo）

- **推送**：只提交 `star-hop/`，推到 `mic1491/floating-isles` 的 `star-hop-game` 分支。
  那個 repo 的 `main` 放的是另一款遊戲，不要合併。
- **更新網址**：重新 clone `mic1491/star-adventure`，把 `index.html` 複製進去，
  提交並推到 `main`。網址 <https://mic1491.github.io/star-adventure/>
- **更新下載檔**：在 `mic1491/star-adventure` 建立下一個版號的 release，附上
  `star-adventure.html`（就是 `index.html` 改名）和 `star-adventure.zip`
  （內含 `星星大冒險/星星大冒險.html` 與 `星星大冒險/說明.txt`；`說明.txt`
  用 UTF-8 含 BOM、CRLF 換行），設為 latest。`說明.txt` 沿用上一版 zip 裡的內容再修改。
- 傳完下載回來比對內容和本機一致。

## 改版分享前

目前的專案沒有附授權條款。主角小星的模型是用 Tripo 免費方案生成的，
該方案的產出**不可商用**。要公開散布改版前，先問原作者。
