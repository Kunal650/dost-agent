# 📤 YouTube / Instagram publish — official API raasta

> Limits aur steps **2026-12-21** ko check kiye gaye hain. Platform
> kabhi bhi badal sakta hai — atko to official docs dekho:
> YouTube Data API v3 aur Meta Instagram Platform docs.

## Pehle sach: password login wala raasta kyun nahi

"Dost Agent khud login karke publish kare" — password daalkar browser
automation se login karna humne **jaan-bujhkar nahi banaya**:

- YouTube/Google aur Instagram/Meta ke rules automated password login
  aur scraping ko mana karte hain. Aisa karne par account **block,
  checkpoint ya ban** ho sakta hai.
- Password code, chat ya file mein rakhna sabse bada suraksha khatra
  hai. Ek leak = poora account gaya.
- 2FA/OTP wale account par woh raasta waise bhi ruk jata hai.

Iske badle Dost Agent **official API** use karta hai. Tum ek baar apne
account se authorize karte ho, token sirf tumhare PC ke environment
variable mein rehta hai, aur publish hamesha tumhare confirm ke baad
hota hai — pehle dry-run preview, phir asal.

**Token/password kabhi chat mein mat bhejo.** Sirf env mein rakho.

---

## ▶️ YouTube — ek baar ka setup (free)

YouTube Data API v3 free hai; paisa nahi, **quota** lagta hai.

1. [Google Cloud Console](https://console.cloud.google.com/) mein naya
   project banao (apne Google account se).
2. **APIs & Services → Library** mein **YouTube Data API v3** enable karo.
3. **OAuth consent screen** banao (External). App ka naam kuch bhi rakho,
   apna email daalo. Scope mein sirf ye rakho:
   `https://www.googleapis.com/auth/youtube.upload`
   (sabse chhoti permission — sirf upload).
   **Thumbnail bhi lagana hai to** ek scope aur rakho:
   `https://www.googleapis.com/auth/youtube` — YouTube ka
   `thumbnails.set` sirf `youtube.upload` scope se nahi chalta
   (403 aayega). Ye bada scope hai (channel manage tak), isliye
   sirf tab lo jab thumbnail chahiye ho; baad mein Google
   account settings se access wapas bhi le sakte ho.
4. **Credentials → Create Credentials → OAuth client ID** banao.
   Type: **Desktop app** (apne PC ke liye sabse aasan).
5. OAuth flow se ek baar authorize karke **refresh token** lo. Google ke
   OAuth Playground (developers.google.com/oauthplayground) se bhi ho
   sakta hai: apna client ID/secret lagao, `youtube.upload` scope chuno,
   authorize karo, code ko token se badlo — refresh token milega.
6. Env lagao (Windows cmd example; Linux/Mac par `export`):

```bat
set YOUTUBE_CLIENT_ID=<tumhara-client-id>
set YOUTUBE_CLIENT_SECRET=<tumhara-client-secret>
set YOUTUBE_REFRESH_TOKEN=<tumhara-refresh-token>
python -m dost_agent
```

Chaaaho to seedha short-lived access token bhi chalega:
`set YOUTUBE_ACCESS_TOKEN=...` (lagbhag 1 ghante mein khatm ho jata hai,
isliye refresh token wala raasta behtar hai — agent khud naya access
token bana lega).

### Publish kaise hoga

```text
/publish status                              setup hai ya nahi
/publish youtube video.mp4 Meri Kahani       dry-run preview (kuch upload nahi)
/publish youtube confirm video.mp4 Meri Kahani   asal upload
```

- Video file agent ke `workspace/` folder ke andar rakho.
- **Privacy default `private`** hai — surakshit. Upload ke baad YouTube
  Studio mein dekhkar khud public karo, ya tool se privacy bolo.
- **Shorts:** title/description mein `#Shorts` rakho aur video 3 minute
  se chhota + vertical (9:16) rakho — YouTube khud Shorts mein lega.
- **AI disclosure:** AI se bana/badla content ho to YouTube Studio mein
  AI disclosure zaroor bharna. Copyright sirf apna/allowed video chadhao.

### Custom thumbnail (v3.0.0)

```text
/publish thumbnail <video-id> thumb.jpg            dry-run preview
/publish thumbnail confirm <video-id> thumb.jpg    asal thumbnail lagao
/publish youtube confirm video.mp4 Meri Kahani --thumbnail thumb.jpg
```

- Video ID ki jagah watch/youtu.be/shorts link bhi chalega.
- Image JPG/PNG/GIF, **2 MB tak**, **1280x720 (16:9)** best; kam se
  kam 640 px chaudi. Agent asal image header aur size jaanchta hai.
- Upload ke saath `--thumbnail` do to video upload hote hi thumbnail
  lag jata hai; thumbnail fail ho (jaise scope kam) to agent sach
  bolega ki video gaya, thumbnail nahi laga — dobara upload mat karo,
  sirf thumbnail wala command chalao.
- Custom thumbnail ke liye channel par phone verification bhi chahiye
  hota hai (YouTube ka niyam) — na ho to API mana kar sakti hai,
  Studio mein check karo.
- Caption/calendar se seedha queue bhi banta hai:
  `/caption queue youtube caption.txt video.mp4 kal 20:00` aur
  `/calendar queue 1 video.mp4` — ye sirf queue hai, asal publish
  hamesha tumhare `/publish queue confirm` se hi hoga.

### YouTube quota sach (2026-12-21 check)

- `videos.insert` (upload) ka apna bucket hai: **default 100 uploads
  per day** per project (June 2026 se). Purani jaankari "1,600 units per
  upload, ~6/day" ab lagu nahi hai.
- Baaki API calls ke liye 10,000 units/day shared bucket hai.
- Quota Pacific Time aadhi raat ko reset hota hai.
- OAuth consent screen **Testing** mode mein ho to refresh token
  **7 din** mein khatm ho sakta hai — phir dobara authorize karna hoga.
  App ko Production mein publish karne se ye rukawat hat ti hai, lekin
  Google verification maang sakta hai. Apne personal use ke liye Testing
  mode + hafte mein ek baar re-authorize bhi chal jata hai.
- Zyada quota chahiye to Google ka quota extension/audit form bharna
  padta hai — personal channel ke liye aam taur par zaroorat nahi.

---

## 📸 Instagram — ek baar ka setup (free, shartein hain)

Instagram Graph API se publish sirf **professional account** par hota
hai. Personal account par API publish nahi hota — ye Meta ka rule hai.

1. Instagram app mein account ko **Business ya Creator** banao
   (Settings → Account type — free hai).
2. Account ko ek **Facebook Page** se link karo.
3. [Meta for Developers](https://developers.facebook.com/) par app
   banao, **Instagram Graph API** product jodo.
4. Permission lo: `instagram_content_publish` (Facebook Login raasta)
   ya `instagram_business_content_publish` (Instagram Login raasta) —
   saath mein Page wali permissions jo Meta maange.
5. Graph API Explorer ya app ke flow se **access token** banao aur apne
   Instagram professional account ki **ID** nikalo (`IG_USER_ID`).
   Lamba chalne wala (long-lived) token banana behtar hai; chhota token
   jaldi khatm hota hai.
6. Env lagao:

```bat
set INSTAGRAM_ACCESS_TOKEN=<tumhara-token>
set IG_USER_ID=<tumhari-ig-account-id>
python -m dost_agent
```

### Publish kaise hoga

```text
/publish status
/publish instagram https://example.com/reel.mp4 Meri reel #kahani
/publish instagram confirm https://example.com/reel.mp4 Meri reel #kahani
```

- ⚠️ **Video ka public https URL chahiye.** Meta khud file fetch karta
  hai — local file, localhost link ya login ke peeche wala link nahi
  chalega. Video apni site/CDN/kisi public jagah rakho, seedha
  `.mp4`/`.mov` link do.
- Flow agent khud karta hai: container banao → processing `FINISHED`
  tak ruko → publish karo. Beech mein fail ho to sach report milegi,
  aadha publish nahi bola jayega.
- Reel format: MP4/MOV, H.264/HEVC, 300 MB tak, 15 minute tak (API se).

### Photo aur Carousel (v3.13.0)

```text
/publish instagram-photo https://example.com/photo.jpg Meri photo #kahani
/publish instagram-photo confirm https://example.com/photo.jpg Meri photo #kahani
/publish instagram-carousel https://example.com/a.jpg,https://example.com/b.jpg Album caption
/publish instagram-carousel confirm https://example.com/a.jpg,https://example.com/b.jpg Album caption
```

- Photo **JPEG** (.jpg/.jpeg) honi chahiye aur public https URL par —
  PNG/WebP Meta mana kar deta hai, agent pehle hi rok dega. Bina
  extension wala CDN link chal sakta hai agar file asal mein JPEG ho.
- Carousel mein **2-10 photo**, comma se alag URL; pehli photo cover
  banti hai. Ek hi URL do baar doge to agent mana karega.
- Caption 2200 character se lamba ho to agent kaatega nahi — ginti ke
  saath mana karega, caption chhota karke phir try karo.
- Carousel beech mein fail ho (koi photo na bane) to parent container
  banta hi nahi — aadha carousel kabhi publish nahi hota. Ban gaye
  child container 24 ghante mein expire ho jate hain.
- URL mein username/password wala hissa kabhi mat do — agent rok dega.

### Instagram limit sach (2026-12-21 check)

- API se **50 published posts per rolling 24 ghante** plan karo. Meta ke
  kuch pages 100 kehte hain, kuch 50 — isliye 50 surakshit hai. Asal
  quota `content_publishing_limit` endpoint batata hai.
- 400 media containers per 24 ghante; container 24 ghante mein expire
  ho jata hai (publish na karo to gaya).
- App Development mode mein ho to sirf app se jude/tester account par
  chalega. Dusron ke account ke liye Meta App Review chahiye — apne
  account ke liye aam taur par kaam chal jata hai.
- Token expire ho jaye to naya token banao; agent saaf bolega, purana
  token chat mein kabhi mat bhejo.

---

## 🛡️ Suraksha ke niyam (agent mein pakke hain)

- **Dry-run default:** bina `confirm` shabd ke sirf preview dikhta hai,
  kuch upload/publish nahi hota.
- **Model khud publish nahi kar sakta:** chat mein agent tool chalaye
  aur confirm likh bhi de, tab bhi asal publish tabhi hoga jab tum
  khud haan kaho (CLI mein y/N poochha jata hai; web mein publish tool
  hamesha preview hi dega).
- **Token kabhi dikhta nahi:** `/publish status` sirf "hai / nahi hai"
  batata hai. Token log, chat history ya tool history mein nahi jata.
- **YouTube privacy default private** — galti se public nahi hoga.
- File workspace sandbox ke andar hi; size/format ki jaanch pehle hoti
  hai; Instagram URL private/localhost ho to ruk jata hai.
- Upload beech mein ruke to agent sach bolega ki publish pakka nahi —
  dobara chadhane se pehle platform par check kar lena, duplicate na ho.
