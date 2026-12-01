# Weekly RSI-7 Scanner v2.3 — Beginner Setup Guide (Bilkul Free)

**Strategy jo is mein hai:**
- Timeframe: **Weekly (1w)**, RSI period **7**
- 🟢 **Bullish:** Weekly RSI-7 **57 se upar cross** kare → Telegram alert
- 🔴 **Bearish:** Weekly RSI-7 **43 se neeche cross** kare → Telegram alert
- **Live price par check** — closing candle ka wait NAHI. Pichli band weekly candles + aaj ki live price ko maujooda week ka close maan kar RSI nikala jata hai. Jaise hi cross ho, agle check par alert.
- **No repeat:** Ek hi crossover dobara NAHI aata jab tak RSI wapas 43–57 ke beech aakar phir cross na kare. Misal: RSI 57 se upar gaya → 1 alert. Phir neeche gir kar dobara upar gaya → tab dusra alert.
- **Coins (v2): Binance Futures ke TAMAM USDT Perpetual coins** — Top 150 nahi. Aaj live count **516 coins** hai (yeh number badalta rehta hai — naye coins list hote hain, kuch delist hote hain; scanner har run par live list leta hai).
- **Batching (v2): har 5 minute par 100 coins.** Phir bot sleep (run khatam), 5 min baad agle 100 coins. Tamam coins scan kar ke dobara pehle 100 se start. Aaj: 516 coins = **6 batches = poora cycle 30 minute.** Har coin har ~30 minute par check hota hai.
- **Loop mode (v2.3 — 1 Dec 2026):** PC/VM par `--loop` se chalao to bot band nahi hota — har batch ke baad sirf **3 minute wait**, phir agla batch. Poora cycle 18 minute. GitHub Actions par 3 minute nahi ho sakta (GitHub ka cron kam se kam 5 minute par chalta hai), is liye 3-minute wala cycle sirf `--loop` mode mein hai. Binance API limit ki fikar nahi — cache hone par har batch mein sirf 1-2 requests hoti hain.
- **Har batch ke baad status message (v2):** signal ho to signal + status, **signal na ho to bhi status aata hai** — taake pata chale bot zinda hai aur batch mukammal hua. (Tum ne kaha tha "agar nahi to bhi send kero" — yehi woh message hai. Band karna ho to neeche dekho.)

**Test kiya hua (26 Nov 2026, live Binance Futures data par):**
- Batch 1/6: 100 coins scan, 0 signal, status aaya, rotation agle batch par gaya ✅
- Batch 2/6: 100 coins scan, 0 signal, status aaya, rotation agle batch par gaya ✅
- Transition test (0GUSDT ko jaan kar neutral kiya, phir Batch 1 dobara): 🔴 BEARISH alert aaya — RSI 23.33, $0.1041 — aur summary mein "1 signal mila" ✅
- Futures API: `fapi.binance.com` is VM se blocked (451) hai, lekin `www.binance.com/fapi` se sab chalta hai — script pehle wohi try karta hai ✅

---

## Pehle ek saaf baat (free hosting ki limit)

**Repo PUBLIC rakho to GitHub Actions minutes public repo par FREE hain — har 5 minute wala schedule bilkul free chalega.**
Agar repo **PRIVATE** hai to free account mein sirf 2,000 minutes/month milte hain aur har 5 min par ~8,640 runs/month banenge — quota ~7 din mein khatam ho jayega. Is liye ya repo Public rakho, ya cron ko `*/15` kar do (tab poora cycle 90 minute ka ho jayega).

---

## Step 1 — Telegram Bot banao (5 minute)

1. Telegram kholo, search karo: **@BotFather**
2. Us ko message bhejo: `/newbot`
3. Bot ka naam do (misal: `RSI Scanner`) — phir username do jo `bot` par khatam ho (misal: `atif_rsi_scanner_bot`) — username unique hona chahiye, agar liya hua ho to dusra try karo.
4. BotFather ek **token** dega, aisa dikhega:
   `123456789:AAEhBOweik6ad9r_QXMENQjcrGbqCrK_anQ`
5. **Token ko kahin save kar lo (Notepad mein). Kisi ko mat bhejo — ye tumhare bot ki chabi hai.**

## Step 2 — Apni Chat ID nikalo (2 minute)

Bot tum ko tab hi message bhej sakta hai jab tum ne us se baat shuru ki ho — is liye:

1. Apne naye bot ko Telegram par kholo aur **/start** dabao (ye step bhoolna sab se aam ghalti hai — bina /start ke koi message nahi aayega).
2. Phir phone/PC ke browser mein yeh link kholo — `<TOKEN>` ki jagah Step 1 wala token daalo:
   `https://api.telegram.org/bot<TOKEN>/getUpdates`
3. Page par aisa text milega — us mein `"chat":{"id":123456789` dhoondo. Woh number hi tumhari **Chat ID** hai.
4. Chat ID bhi Notepad mein save kar lo.

> Shortcut: Telegram par **@userinfobot** ko `/start` bhejo — woh bhi tumhari ID bata dega.

## Step 3 — GitHub par repo banao aur files daalo (3 minute)

1. [github.com](https://github.com) par free account banao (agar nahi hai) aur login karo.
2. Upar `+` → **New repository** → naam do: `crypto-rsi-scanner` → **Public rakho** (upar wali quota wali baat ki wajah se) → **Create repository**.
   - Agar v1 wala repo pehle se bana hua hai to usi mein nayi files daal do — purani files replace kar do.
3. Is zip ko apne PC par extract karo: `crypto-rsi-scanner.zip` (is guide ke saath mili hai).
4. GitHub repo page par **"uploading an existing file"** link par click karo, phir extract ki hui folder ki **saari files aur `.github` folder** ko drag kar ke wahan chhoro → **Commit changes** dabao.
   - Zaroori files: `rsi_scanner.py`, `requirements.txt`, `state.json`, `rotation.json`, aur `.github/workflows/scanner.yml`
   - `.github` folder nazar na aaye to chinta nahi — drag karne par woh bhi upload ho jata hai.
5. **Token ko kabhi repo mein file ke andar mat likhna.** Token sirf Secrets mein jayega (agli step).

## Step 4 — Secrets daalo aur scanner chalao (2 minute)

1. Repo page par **Settings** → left menu mein **Secrets and variables** → **Actions** → **New repository secret**.
2. Pehla secret:
   - Name: `TELEGRAM_BOT_TOKEN`
   - Secret: Step 1 wala token → **Add secret**
3. Dusra secret:
   - Name: `TELEGRAM_CHAT_ID`
   - Secret: Step 2 wali Chat ID → **Add secret**
4. Repo page par **Actions** tab kholo → agar GitHub "enable workflows" kahe to enable karo → left mein **RSI Weekly Scanner** dikhega → **Run workflow** → **Run workflow** dabao.
5. Run par click kar ke log dekho — aakhir mein aisa likha hona chahiye:
   `Batch 1/6 done — scanned 100, bullish: 0, bearish: 0. Agla batch: 2/6.`
   Telegram par pehla status message bhi aa jana chahiye: "📊 Batch 1/6 mukammal — koi signal nahi".
6. Is ke baad scanner **khud har 5 minute par chalega** — har run mein ek batch, phir sleep. Tum ko kuch nahi karna.

**Pehla poora cycle (30 minute, 6 batches) mein signal aana mushkil hai — ye SAHI hai.** Pehla cycle sirf baseline set karta hai (har coin ki maujooda state save karta hai), taake pehle hi din un sab coins ke alert na aa jayein jo pehle se 57 se upar ya 43 se neeche hain. Us ke baad se sirf **naye** cross par alert aayega.

**Telegram test karna ho to:** browser mein yeh link kholo (TOKEN aur CHAT_ID apne daalo):
`https://api.telegram.org/bot<TOKEN>/sendMessage?chat_id=<CHAT_ID>&text=test`
Agar Telegram par `test` aa gaya to bot bilkul theek hai.

---

## Step 5 — Telegram message kaisa aayega?

**Bullish signal:**
```
🟢🟢🟢
BULLISH CROSSOVER
Coin: BTC / USDT
Price: $61,101.78
Weekly RSI (7): 58.45 — crossed ABOVE 57
Time (PKT): 26 Nov 2026, 09:45:12 AM PKT
Live price par signal — closing candle ka wait nahi kiya.
```

**Bearish signal:**
```
🔴🔴🔴
BEARISH CROSSDOWN
Coin: ETH / USDT
Price: $1,707.04
Weekly RSI (7): 41.20 — crossed BELOW 43
Time (PKT): 26 Nov 2026, 09:45:12 AM PKT
Live price par signal — closing candle ka wait nahi kiya.
```

**Har batch ke baad status (signal ho ya na ho):**
```
📊 Batch 2/6 mukammal — koi signal nahi
Coins scan kiye: 100 (BRETT se F tak)
Bullish: 0  |  Bearish: 0
Total Futures coins: 516  |  Agla batch: 3/6 (5 min mein)
Time (PKT): 26 Nov 2026, 09:57:21 AM PKT
Koi signal nahi — is batch mein koi coin 57 se upar ya 43 se neeche cross nahi hua.
```
Signal mile to status mein woh coins bhi likhe hote hain (🟢/🔴 ke saath).

**Fail-safe (v2.1):** Agar batch Binance/API ki wajah se fail bhi ho jaye to Telegram par **⚠️ error message** aayega (wajah ke saath) — khamoshi nahi hogi. Agla batch 5 min mein dobara try karega. Matlab har 5 minute par *koi na koi* message aayega: signal, ya "koi signal nahi" wala status, ya fail hone par error message.

**Skip rule (v2.2):** Agar kisi coin ka data (klines ya live price) na mile to sirf woh coin **skip** ho jata hai — poora batch fail nahi hota, error bhi nahi aata. Summary mein "Skip kiye: N coins" likha hoga. Error sirf tab aata hai jab batch ke **kisi coin ka bhi** data na mile (matlab Binance/API hi down hai).

- 🟢 bara green dot = bullish, 🔴 bara red dot = bearish
- Time hamesha **Pakistan time (PKT)** mein hota hai
- Status har 5 minute par aata hai — din mein ~288 messages. Agar zyada lage to status band kar do: repo mein `.github/workflows/scanner.yml` kholo → `SEND_SUMMARY: "true"` ko `SEND_SUMMARY: "false"` kar do → Commit. Signal tab bhi aate rahenge, sirf status band hoga.

---

## §6 — PC / VM par chalana ho to (bina GitHub ke)

GitHub ke bajaye apne PC par chalana ho to script khud loop mein chal sakta hai — bot band nahi hota, har batch ke baad sirf 3 min wait, phir agla batch, khud hi. (GitHub Actions par 3 minute nahi ho sakta — GitHub ka cron kam se kam 5 minute par chalta hai. Is liye 3-minute wala cycle sirf yahin `--loop` mode mein hai.)

```
pip install requests
set TELEGRAM_BOT_TOKEN=tumhara_token
set TELEGRAM_CHAT_ID=tumhari_chat_id
python rsi_scanner.py --loop
```

Aur options:
- `python rsi_scanner.py --dry-run` — Telegram nahi bhejega, sirf print karega (test)
- `python rsi_scanner.py --batch 2` — sirf Batch 3 scan kare (0 se shuru hota hai)
- `python rsi_scanner.py --all` — ek hi run mein tamam coins (test ke liye)
- `python rsi_scanner.py --test-telegram` — Telegram par test message

Oracle Cloud Always Free VM par bhi yahi `--loop` wala tareeqa hai — PC band ho to bhi chalta rahega, aur GitHub quota ki fikar nahi.

---

---

## §7 — Baaqi free hosting options (8 Nov wali list, is scanner ke liye)

GitHub ke ilawa ye options bhi hain — 8 Nov ko trading bot ke liye bhi yehi bataye thay. Har ek ki asal limit saaf likh raha hoon, taake baad mein dhoka na ho.

| Option | Card? | 24/7? | Is scanner ke liye kaisa? |
|---|---|---|---|
| **GitHub Actions (pehla tareeqa)** | Nahi | Haan (har 5 min cron) | **Best** — bina card, Public repo par free |
| **Oracle Cloud Always Free** | Haan, sirf verification (charge nahi) | Haan, asli VM | **Best 24/7** — PC band ho to bhi chalta hai |
| **Waifly** | Nahi | Haan | Acha — bina card, chhota server lekin scanner ke liye kaafi |
| **Google Cloud e2-micro Always Free** | Haan, verification ke liye | Haan, asli VM | Acha — Oracle jaisa, thoda chhota VM |
| **PythonAnywhere (free)** | Nahi | Nahi (always-on nahi) | Slow — sirf scheduled task se, 5 min nahi milega |
| **GratisVPS** | Nahi | Haan (jab mile) | Kamzor — reliability kam, kabhi kabhi milta hi nahi |
| Render free / Replit free | Nahi | Nahi (so jata hai) | **Nahi** — free server 15 min baad sleep ho jata hai |
| Railway | — | — | **Nahi** — sirf $5 trial, us ke baad payment |
| AWS free tier | Haan | Haan | **Nahi (lifetime nahi)** — sirf 12 mahine free, phir bill |

### 7.1 Oracle Cloud Always Free (oracle.com)

- **Kya milta hai:** Hamesha free VMs — 2 chhote AMD VMs, aur Ampere A1 (4 OCPU, 24 GB RAM tak) free tier mein. Is scanner ko 1 GB RAM bhi kaafi hai.
- **Card:** Account banate waqt card verification ke liye mangta hai, **charge nahi karta**. Yehi is ki sab se bari shart hai.
- **Setup (mukhtasar):**
  1. [cloud.oracle.com](https://cloud.oracle.com) par account banao → Compute → Instance → Create (Always Free shape chuno, Ubuntu image).
  2. SSH se VM mein jao, phir:
     ```
     sudo apt update && sudo apt install -y python3-pip git
     git clone <tumhara GitHub repo> crypto-rsi-scanner
     cd crypto-rsi-scanner
     pip3 install requests
     ```
  3. Token/Chat ID environment mein daalo (`.bashrc` mein export kar do, ya ek `.env` file — kabhi GitHub par mat daalo):
     ```
     export TELEGRAM_BOT_TOKEN=tumhara_token
     export TELEGRAM_CHAT_ID=tumhari_chat_id
     ```
  4. Loop mein chalao (har 3 min agla batch, khud hi — bot band nahi hota):
     ```
     nohup python3 rsi_scanner.py --loop > scanner.log 2>&1 &
     ```
     Ya behtar: `crontab -e` mein ye line daalo taake VM restart ho to bhi khud chal jaye:
     ```
     @reboot cd /home/ubuntu/crypto-rsi-scanner && /usr/bin/python3 rsi_scanner.py --loop >> scanner.log 2>&1
     ```
- **Faida:** GitHub quota ki fikar nahi, 5-min cycle pakka, PC band ho to bhi chalta hai.

### 7.2 Google Cloud e2-micro Always Free (cloud.google.com)

- **Kya milta hai:** Hamesha free `e2-micro` VM (1 vCPU, 1 GB RAM, 30 GB disk) — sirf kuch US regions mein (jaise `us-east1`, `us-west1`, `us-central1`).
- **Card:** Verification ke liye card chahiye, charge nahi karta (Always Free limit ke andar raho to).
- **Setup:** Oracle jaisa hi hai — VM banao (Ubuntu), SSH karo, wahi 4 steps (Python, files, token, `--loop` ya cron).
- **Dhyaan:** $300 wala trial alag hai — woh khatam ho jata hai. Sirf **Always Free** wali cheezein use karo, warna bill aa sakta hai. Billing alerts on kar lo.

### 7.3 Waifly (waifly.com)

- **Kya milta hai:** Free forever plan — **bina credit card / PayPal**, Python support, ~300 MB RAM, ~1 GB storage, 24/7 chalta hai.
- **Shart:** Server agar 3 din offline rahe to suspend ho jata hai — matlab beech mein band mat hone do; scanner khud har 5 min chalta rahega to ye masla nahi aayega.
- **Setup (mukhtasar):**
  1. Waifly par account banao → New Python app banao.
  2. Files upload karo (`rsi_scanner.py`, `requirements.txt`) — `pip install -r requirements.txt` wahan se hoga.
  3. Dashboard mein Environment Variables daalo: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`.
  4. Start command: `python rsi_scanner.py --loop`
- **Faida:** Bina card ke asli 24/7. **Limit:** RAM chhoti hai (300 MB) — is scanner ke liye kaafi hai (yeh ~50 MB use karta hai), lekin is par bhaari cheezein mat chalana.

### 7.4 PythonAnywhere (pythonanywhere.com)

- **Kya milta hai:** Free account, **bina card**. 1 web app aur scheduled tasks milte hain.
- **Shart (zaroori):** Free plan **always-on nahi hai** — script khud 24/7 nahi chal sakta. Sirf **Scheduled Task** se chala sakte ho.
- **Is scanner ke liye tareeqa:** Tasks tab mein ek task banao jo har ghante (ya roz) `python3 rsi_scanner.py` chalaye — har run mein ek batch (100 coins) scan hoga, poora cycle 6 ghante mein. 5-minute wala cycle is par **nahi** milega.
- **Faida:** Bina card, bilkul beginner-friendly, files wahin save rehti hain (`state.json` / `rotation.json` bhi).

### 7.5 GratisVPS (gratisvps.com)

- **Kya milta hai:** Free VPS, **bina card**.
- **Shart:** Reliability sab se kam hai — free VPS kabhi kabhi available hi nahi hota, aur server band/slow ho sakta hai. Is liye ye **aakhri option** hai, pehli pasand nahi.
- **Setup:** VPS mile to Oracle jaisa hi — Ubuntu, Python, files, `--loop`.

### 7.6 Jo lifetime free NAHI hain (galti se bhi mat lena)

- **Render free:** Server 15 minute inactive rehne par **sleep** ho jata hai — scanner ruk jayega.
- **Replit free:** Ab free plan mein always-on **nahi** hai — band ho jata hai.
- **Railway:** Sirf $5 trial credit, khatam hote hi payment mangta hai.
- **AWS Free Tier:** Sirf **12 mahine** free hai, us ke baad bill aata hai — lifetime nahi.

**Meri salah (is scanner ke liye):** Pehle **GitHub Actions (Public repo)** se shuru karo — 10 minute mein chal jayega, bina card. Agar baad mein 5-minute se tez ya bilkul pakka 24/7 chahiye to **Oracle Always Free** par `--loop` se chala lo. Bina card ke 24/7 chahiye to **Waifly** try karo.

---

## Badalna kya ho to kya karein?

| Kya badalna hai | Kahan badlein |
|---|---|
| Ek batch mein coins (100 se 50 ya 200) | Workflow mein `BATCH_SIZE: "100"` badlo, ya `rsi_scanner.py` mein `BATCH_SIZE` |
| Loop mode mein wait 3 → 5 min (ya koi aur) | `python rsi_scanner.py --loop --interval 300` (seconds mein), ya `BATCH_INTERVAL_SEC=300` set karo |
| Check ka waqt 5 → 15 min | `.github/workflows/scanner.yml` mein `*/5` → `*/15` (poora cycle tab 90 min ka hoga) |
| Batch status band karna | Workflow mein `SEND_SUMMARY: "true"` → `"false"` |
| Bullish level 57 → koi aur | `rsi_scanner.py` mein `BULL_LEVEL = 57.0` |
| Bearish level 43 → koi aur | `rsi_scanner.py` mein `BEAR_LEVEL = 43.0` |
| Kisi coin ko dobara alert chahiye | `state.json` mein us coin ki `"state"` ko `"neutral"` kar do aur commit karo — agle us ke batch par agar woh abhi bhi 57 se upar / 43 se neeche hai to alert aa jayega |
| Rotation dobara Batch 1 se start karni ho | `rotation.json` mein `"next_batch": 0` kar do aur commit karo |

## Masle aur hal

| Masla | Hal |
|---|---|
| Telegram par kuch nahi aa raha | Pehle bot ko **/start** bhejo (Step 2) — ye sab se aam wajah hai. Phir Step 4 wala test link try karo. |
| GitHub Actions fail ho raha hai | Actions tab → fail hua run → log mein aakhri lines dekho. Aam wajah: secret ka naam ghalat likha (`TELEGRAM_BOT_TOKEN` exact hona chahiye). |
| Hamesha Batch 1 hi scan ho raha hai | `rotation.json` commit ho raha hai ya nahi — Actions log mein "State wapas save karo" step dekho. Agar push fail ho to repo Settings → Actions → General → Workflow permissions ko **Read and write** karo. |
| Har run par wohi alert dobara aa raha hai | `state.json` commit ho raha hai ya nahi — upar wali line dekho. |
| Pehle cycle mein 0 signal | Ye sahi hai — baseline set ho rahi hai (Step 4, point 6). |
| Batch fail ho gaya (⚠️ message aaya) | Message mein wajah likhi hogi — aam tor par Binance ka data na milna; kuch karne ki zaroorat nahi, agla batch 5 min mein khud try karega. Agar har batch fail ho raha ho to Actions log dekho. |
| Summary mein "Skip kiye" likha hai | Kuch coins ka data nahi mila, woh skip ho gaye — batch baaqi coins ke saath mukammal hua. Ye normal hai; agle cycle mein woh coins dobara try honge. |
| "Binance Futures se data nahi mila" | Script `www.binance.com/fapi` pehle try karta hai, phir `fapi.binance.com` — dobara run karo, aksar khud theek ho jata hai. |
| Token kisi ko dikh gaya / leak ho gaya | BotFather par `/revoke` karo — purana token khatam, naya milega. Naya token Secrets mein daal do. |

## Files (v2)

- `rsi_scanner.py` — poora scanner v2.3 (Binance Futures, batching, rotation, summary, 3-min loop)
- `requirements.txt` — sirf `requests`
- `state.json` — har coin ki aakhri state (repeat rokne ke liye) — shuru mein khaali `{}`
- `rotation.json` — agla batch kaun sa hai — shuru mein `{"next_batch": 0}`
- `.github/workflows/scanner.yml` — har 5 minute par GitHub Actions run (ek batch per run)
- `SETUP_GUIDE_URDU.md` — yeh guide
