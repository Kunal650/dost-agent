#!/usr/bin/env python3
"""Generate exactly 800 agent skills (25 categories x 32) for Kunal's free open-source agent.
Each entry: "Title|specific focus|deliverable". v0.10: har skill mein input sawaal,
kadam-dar-kadam workflow, ready template/example, quality checklist, aam galtiyan
aur Hinglish+English+spelling-variant triggers. v0.11 (round 2): har skill mein
worked "Namuna jawab", "Agla kadam" related-skill chaining (asli slugs, verifier
jaanchta hai), beginner/advanced level guidance, aur frontmatter mein
output_length + time_estimate — sab per-category data aur skill ke apne
focus/deliverable se banta hai, isliye gehrai bhi hai aur regenerable bhi.
v1.1 (round 3): Devanagari triggers (कहानी/दुकान/बजट jaisi query bhi match),
har skill mein Ye karo/Ye mat karo jodiyan, aage ke follow-up sawaal,
voice-mode hidayat aur category expert tip.
Run: python3 tools/generate_skills.py   (regenerates skills/, skills/index.json, skills/index.md)
"""
import json, re, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # repo root (script lives in tools/)

# category -> (workflow steps, safety note, [20 purani + 12 nayi v2.0 skills])
DATA = {
"hindi-writing": (["Samjho kahani ka mood, audience aur lambai","Ek majboot hook se shuru karo, pehle 3 line mein sawaal khada karo","Har scene mein ek naya mod ya jaankari do","Dialogue chhota aur natural rakho, Hinglish jahan suit kare","Ant mein cliffhanger ya emotional payoff do, phir proofread karo"],
 "Original kaam likho; kisi aur ki kahani copy mat karo. Bachchon se juda koi galat content kabhi nahi.",
 ["Suspense Kahani Hook|pehli 3 line mein raaz wala hook|5 hook options",
  "Cliffhanger Ending|episode ke ant mein adhoora sawaal|3 cliffhanger endings",
  "Character Sheet|kirdaar ki aadat, darr aur chahat|1-page character sheet",
  "Dialogue Polish|lambe dialogue ko natural banana|edited dialogue block",
  "Serial Episode Outline|roz ke episode ki chain outline|episode beat sheet",
  "Villain Design|samajh aane wala khalnayak|villain profile + motive",
  "Plot Twist Bank|bina dhokha diye twist|10 twist ideas with setup",
  "Emotional Scene|rona/maafi wala scene bina over-drama|scene draft",
  "Comedy Scene Hindi|desi humour timing|comedy scene with punchlines",
  "Romance Scene Saaf|saaf-suthra pyaar wala pal|scene draft",
  "Horror Atmosphere|bina khoon-kharabe ke darr|atmosphere paragraph set",
  "Title Generator Hindi|click-worthy Hindi titles|15 titles ranked",
  "Blurb Lekhan|kahani ka 4-line parichay|3 blurb versions",
  "Continuity Check|pichhle episodes se mel khana|continuity error list",
  "Pacing Fix|slow hisse tez karna|pacing notes per scene",
  "Opening Scene Rewrite|kamzor shuruaat sudharna|rewritten opening",
  "Listener Message|episode ke saath chhota sandesh|400-char listener message",
  "Story Bible|poori series ka record|story bible document",
  "Subplot Planner|side kahani main se jodna|subplot map",
  "Finale Planning|ant ke sawaalon ka jawab|finale outline"]),

"youtube-video": (["Pehle 2 second ka hook likho","Script ko bolne wali bhasha mein rakho, padhne wali mein nahi","Har 20-30 second mein visual badlo","Captions bade aur saaf rakho","Thumbnail/title jodi test karo, phir publish checklist chalao"],
 "Copyrighted music/video mat use karo; AI content hai to disclosure do. Views ki guarantee kabhi mat do.",
 ["Video Hook 2 Second|pehle 2 second mein rokna|5 hooks",
  "Long Video Script|8-10 minute ki script structure|full script outline",
  "Shorts Script 45s|45 second ki tez script|timed script",
  "Thumbnail Text|3-4 shabd ka thumbnail text|10 thumbnail texts",
  "Title CTR Check|title ki click taakat|scored titles + fixes",
  "Retention Graph Plan|beech mein bore hone se bachana|retention beat map",
  "B-Roll List|scene ke hisaab se visuals|shot list",
  "Voiceover Direction|TTS ke liye pause aur zor|marked-up script",
  "Caption Style|Roman Hindi captions|caption style guide",
  "Description SEO|description aur tags|ready description block",
  "Pinned Comment|comment se baatcheet shuru|3 pinned comments",
  "Series Planning|video series ka calendar|4-week series plan",
  "Analytics Samjho|views/CTR/retention padhna|simple analytics report",
  "Comment Reply Draft|comments ke jawab|reply drafts",
  "Community Post|poll aur update post|5 community posts",
  "Live Stream Plan|live ka flow aur sawaal|live run-sheet",
  "Repurpose Video|ek video se shorts/reels|repurpose map",
  "Copyright Safety|music/footage ke niyam|safety checklist",
  "Upload Checklist|publish se pehle jaanch|upload checklist",
  "Channel Audit|channel ki kamzori dhoondhna|audit report"]),

"instagram-social": (["Ek reel = ek idea rakho","Hook pehle frame par text mein dikhao","Caption mein sawaal poochho taaki comment aaye","Hashtag kam aur relevant rakho","Post ke baad pehle ghante comments ka jawab do"],
 "Fake followers/likes kabhi nahi; spam DM/comment nahi. Dusron ki photo bina ijazat nahi.",
 ["Reel Hook Frame|pehla frame rokne wala|5 hook frames",
  "Reel Caption Hinglish|dukaan/shop ke liye caption|caption + hashtags",
  "Bio Optimizer|bio mein saaf vaada|3 bio options",
  "Highlight Covers|highlight ke naam aur cover|highlight plan",
  "Story Poll Ideas|story se engagement|10 story ideas",
  "Carousel Outline|sikhane wala carousel|slide-by-slide outline",
  "Hashtag Set|chhota relevant set|3 hashtag sets",
  "Comment Jawab|naye comments ke jawab|reply drafts",
  "DM Script Shop|dukaandaar ko pehla DM|DM script (no spam)",
  "Profile Audit|profile ki pehli jhalak|audit notes",
  "Reel Series Plan|roz ki reel ka rotation|14-day reel calendar",
  "Trending Audio Check|audio use karna safe hai ya nahi|audio decision note",
  "Collab Pitch|dusre creator se collab maangna|pitch message",
  "UGC Request|customer se photo/video maangna|request message",
  "Giveaway Rules Saaf|bina jhooth ke giveaway|giveaway post draft",
  "Insight Samjho|reach/saves padhna|insight summary",
  "Caption Hook Lines|caption ki pehli line|20 hook lines",
  "Festival Post|tyohar par post|festival post draft",
  "Behind Scenes|kaam ke peeche ki jhalak|BTS shot list",
  "Profile Link Page|bio link ka sahi use|link page plan"]),

"freelance-business": (["Client ki asli zaroorat ek line mein likho","Daam kaam ke hisaab se rakho, ghante se nahi","Pehle chhota sample, phir bada kaam","Har baat likhit mein rakho","Delivery ke baad review maango"],
 "Jhoothe vaade aur fake review kabhi nahi. Payment platform ke bahar le jaane wale scam se bacho.",
 ["Gig Title SEO|Fiverr gig ka title|5 gig titles",
  "Gig Description|gig ki saaf description|ready gig copy",
  "Package Pricing|3 package ke daam|pricing table",
  "Proposal Lekhan|job par proposal|proposal draft",
  "Client Sawal Jawab|buyer ke sawaal|reply templates",
  "Sample Portfolio|kaam ke namoone sajana|portfolio plan",
  "Rate Badhana|daam badhane ki baat|rate-increase message",
  "Revision Handle|baar-baar badlav sambhalna|revision reply",
  "Scam Pehchan|fake order pehchanna|scam checklist",
  "Delivery Note|kaam saunpne ka sandesh|delivery message",
  "Review Maangna|imaandari se review|review request",
  "Niche Choose|kis kaam mein mahir banna|niche decision sheet",
  "Competitor Dekho|dusre sellers se seekhna|competitor notes",
  "Upwork Profile|profile ka saar|profile overview draft",
  "Truelancer Proposal|Indian client ke liye|proposal draft",
  "Time Tracking|kaam ka samay ginna|weekly time report",
  "Invoice Banana|saaf invoice|invoice template",
  "Client Followup|purane client ko yaad dilana|follow-up message",
  "Skill Gap Plan|nayi skill seekhne ka plan|30-day skill plan",
  "Monthly Income Report|mahine ki kamai ka hisaab|income report"]),

"bolosite-shop-marketing": (["Dukaandaar ki bhasha mein bolo, tech shabd kam","Pehle demo dikhao, phir samjhao","Free fayda pehle, Pro baad mein","QR aur WhatsApp order par zor do","Har daava website se mel khaye"],
 "Jhoothe customer/testimonial/count kabhi mat banao. Example shop ko example hi bolo.",
 ["Dukaan Pitch 30s|30 second ki pitch|pitch script",
  "WhatsApp Status Copy|status ke liye copy|3 status texts",
  "Market Visit Plan|bazaar mein dukaan visit|visit plan + log",
  "Objection Jawab Mehnga|mehnga hai ka jawab|objection replies",
  "Objection Jawab Time|time nahi hai ka jawab|objection replies",
  "Demo Script|2 minute live demo|demo steps",
  "QR Poster Copy|counter poster ke shabd|poster copy",
  "Mithai Shop Angle|mithai dukaan ke liye reel|reel script",
  "Kirana Angle|kirana rate list angle|reel script",
  "Salon Angle|salon booking angle|reel script",
  "Dhaba Angle|dhaba menu angle|reel script",
  "Boutique Angle|boutique collection angle|reel script",
  "Clinic Angle|clinic timing angle|reel script",
  "Pro Upsell 99|₹99 Pro samjhana|upsell message",
  "Partner Pitch|partner kamai samjhana|partner pitch",
  "Google Profile Tip|Google par dukaan + link|setup steps",
  "Festival Offer Page|tyohar offer page copy|offer copy",
  "Price Board Photo|rate board se website|photo-to-site steps",
  "Referral Maangna|dukaandaar se referral|referral script",
  "Shop Followup|visit ke baad follow-up|follow-up message"]),
}

DATA.update({
"coding": (["Problem ko chhote hisso mein todo","Pehle chalta hua chhota version banao","Error message dhyaan se padho","Ek baar mein ek badlav test karo","Code ke saath chhota README likho"],
 "Dusre ka code bina license dekhe copy mat karo. Password/key code mein kabhi mat likho.",
 ["Python Script Banana|roz ke kaam ki script|working script",
  "Bug Dhoondhna|error ki jad pakadna|bug report + fix",
  "HTML Page Banana|simple web page|html file",
  "CSS Styling|page sundar banana|styled page",
  "JavaScript Basics|button/click wala kaam|js snippet",
  "API Samjho|API call karna seekho|api example code",
  "Git Basics|commit/push ke steps|git cheat sheet",
  "GitHub README|repo ka parichay|README draft",
  "File Automate|files rename/sort|automation script",
  "Web Scraping Saaf|ijazat wali site se data|scraper + rules",
  "Database Basics|table aur query|sql examples",
  "Test Likhna|code ki jaanch|test cases",
  "Code Review|code ki kamzori|review notes",
  "Regex Helper|pattern se text dhoondhna|regex + explanation",
  "JSON Samjho|json padhna/likhna|json examples",
  "Bot Banana|telegram/whatsapp bot basics|bot skeleton",
  "Deploy Free|free hosting par site|deploy steps",
  "Performance Fix|slow code tez karna|optimization notes",
  "Security Code Check|code mein suraksha chhed|security checklist",
  "Project Idea Chhota|seekhne ke liye project|project plan"]),

"web-research": (["Sawaal ko saaf shabdon mein likho","Kam se kam 2-3 source dekho","Tareekh aur source ki vishwasniyata jaancho","Tathya aur raay alag rakho","Jawab ke saath source link do"],
 "Afwaah ko tathya mat bano. Purani jaankari ko nayi mat batao; tareekh hamesha dekho.",
 ["Topic Research|kisi vishay ki khoj|research summary",
  "Price Compare|daam tulna|comparison table",
  "Product Review Check|review asli hai ya fake|review analysis",
  "News Verify|khabar ki sachchai|verification note",
  "Competitor Research|bazaar ke khiladi|competitor table",
  "Keyword Research|search shabd dhoondhna|keyword list",
  "Trend Dekho|chal raha trend|trend brief",
  "Source Quality|source bharosemand hai|source rating",
  "Fact Check Claim|daave ki jaanch|fact-check verdict",
  "Market Size Samjho|bazaar kitna bada|market note",
  "App Compare|apps ki tulna|app comparison",
  "Course Dhoondhna|free course khojna|course shortlist",
  "Job Market Research|naukri ka bazaar|job market brief",
  "Local Shop Research|ilaake ki dukaanen|shop list",
  "Scheme Jaankari|sarkari yojana ki jaankari|scheme summary",
  "Exam Pattern Research|pariksha ka pattern|pattern summary",
  "Tool Dhoondhna|free tool khojna|tool shortlist",
  "Book Summary Khoj|kitab ka saar|book summary",
  "History Research|itihaas ki jaankari|history note",
  "Research Report|khoj ko report banana|structured report"]),

"productivity": (["Aaj ke 3 sabse zaroori kaam chuno","Bade kaam ko 25-minute hisso mein todo","Phone door rakhkar ek kaam karo","Ho gaya to tick karo, aage badho","Raat ko kal ki list banao"],
 "Thakaan ko nazarandaaz mat karo; neend aur aaram bhi plan ka hissa hai.",
 ["Din Ki Planning|aaj ka plan|day plan",
  "Todo List Saaf|bikhri list saaf karna|prioritized list",
  "Pomodoro Plan|focus ke hisse|focus schedule",
  "Hafta Planning|hafte ka naksha|weekly plan",
  "Goal Todo|bade goal ke chhote kadam|goal breakdown",
  "Time Audit|samay kahan jata hai|time audit report",
  "Subah Routine|subah ki aadat|morning routine",
  "Raat Review|din ka hisaab|night review template",
  "Note Banana|saaf notes|structured notes",
  "Meeting Notes|baatcheet ke notes|meeting summary",
  "Reminder System|yaad dilane ka tareeka|reminder plan",
  "File Organize|files sajana|folder structure",
  "Inbox Zero|message/email saaf|inbox plan",
  "Habit Tracker|aadat ginna|habit tracker table",
  "Distraction Kam|dhyaan bhatakna rokna|distraction plan",
  "Deep Work Block|gehra kaam ka samay|deep work schedule",
  "Decision Matrix|faisla lene ka tareeka|decision table",
  "Weekly Review|hafte ka review|weekly review",
  "Calendar Plan|calendar sajana|calendar plan",
  "Energy Management|taakat ke hisaab se kaam|energy plan"]),

"money-finance": (["Aamdani aur kharch alag likho","Pehle zaroorat, phir shauk","Chhoti bachat roz ki aadat banao","Koi bhi scheme mein paisa lagane se pehle jaancho","Har mahine hisaab dekho"],
 "Nivesh ki guarantee kabhi mat do. Ye jaankari hai, financial salah nahi; bada faisla expert se poochho.",
 ["Budget Banana|mahine ka budget|budget table",
  "Kharch Track|kharch likhna|expense tracker",
  "Bachat Plan|bachat ka lakshya|savings plan",
  "Udhaar Samjho|karz ka bojh|debt payoff plan",
  "EMI Samjho|kist ka hisaab|emi calculation",
  "UPI Safety|online payment suraksha|safety checklist",
  "Scam Call Pehchan|dhokha call pehchanna|scam red flags",
  "Bank Account Basics|khata samajhna|banking guide",
  "PAN Aadhaar Kaam|dastavej ke kaam|document guide",
  "Tax Basics India|tax ki buniyadi baat|tax summary",
  "GST Samjho|GST kab chahiye|gst guide",
  "Invoice Hisab|bill ka hisaab|invoice summary",
  "Price Decide|cheez ka daam rakhna|pricing worksheet",
  "Profit Margin|munafa ginna|margin calculation",
  "Emergency Fund|mushkil ke liye paisa|fund plan",
  "Insurance Samjho|beema ki buniyad|insurance guide",
  "SIP Samjho|SIP kya hai|sip explainer",
  "Share Bazaar Basics|bazaar ki buniyad|market explainer",
  "Side Income Ideas|extra kamai ke vichaar|idea list with effort",
  "Monthly Money Report|mahine ka paisa report|money report"]),

"learning-study": (["Pehle poora naksha dekho, phir hisse padho","Padhne ke baad bina dekhe yaad karo","Galtiyon ki list banao aur dohrao","Roz thoda, lekin roz","Seekha hua kisi ko samjhao"],
 "Exam mein nakal ki madad kabhi nahi. Samajhna ratne se behtar hai.",
 ["Study Plan|padhai ka plan|study timetable",
  "Notes Short|lambe chapter ke notes|short notes",
  "Yaad Karna|yaad rakhne ki trick|memory aids",
  "English Seekho|roz ki English|daily english plan",
  "Maths Practice|ganit abhyaas|practice set",
  "Science Samjho|vigyaan saral bhasha|science explainer",
  "History Timeline|itihaas ki rekha|timeline",
  "Geography Map|naksha samajhna|map notes",
  "Computer Basics|computer ki buniyad|computer guide",
  "Typing Speed|typing tez karna|typing plan",
  "Exam Revision|pariksha se pehle dohrana|revision plan",
  "Question Practice|sawaal abhyaas|question set",
  "Weak Topic Fix|kamzor vishay sudharna|fix plan",
  "Book Reading Plan|kitab padhne ka plan|reading schedule",
  "YouTube Se Seekho|video se seekhna|learning playlist plan",
  "Language Practice|bhasha abhyaas|practice routine",
  "Handwriting Sudhar|likhai saaf karna|handwriting drills",
  "Concentration Badhao|dhyaan lagana|focus exercises",
  "Career Course Choose|course chunna|course decision",
  "Self Test|khud ki jaanch|self-test quiz"]),
})

DATA.update({
"health-habits": (["Chhoti aadat se shuru karo","Neend, paani aur chalana pehle theek karo","Roz ka record rakho","Dard/bimari mein doctor ko dikhao","Ek hafte baad badlav dekho"],
 "Ye doctor ki salah nahi hai. Bimari, dard ya dawa ke liye hamesha doctor se poochho.",
 ["Neend Sudhar|neend ki aadat|sleep plan",
  "Paani Peena|roz paani ka hisaab|water tracker",
  "Subah Walk|roz chalana|walking plan",
  "Ghar Exercise|bina saaman kasrat|home workout",
  "Khana Plan Saaf|saaf khana plan|meal plan",
  "Weight Track|wazan ginna|weight log",
  "Aankh Aaram|screen se aankh bachana|eye-care routine",
  "Peeth Dard Aadat|baithne ki aadat|posture tips",
  "Stress Kam|tanaav ghataana|calm routine",
  "Mobile Kam|screen time ghataana|screen plan",
  "Daant Saaf|munh ki safai|dental routine",
  "Haath Dhona|bimari se bachaav|hygiene checklist",
  "Garmi Se Bachav|loo se bachaav|heat safety",
  "Barsaat Bimari|barsaat mein savdhani|monsoon checklist",
  "First Aid Basics|chhoti chot ka ilaaj|first-aid guide",
  "Dawa Yaad|dawa ka samay|medicine reminder plan",
  "Doctor Visit Taiyaari|doctor ko kya batana|visit notes",
  "Report Samjho|test report ki bhasha|report explainer",
  "Nashta Ideas|sehatmand nashta|breakfast list",
  "Weekly Health Review|hafte ki sehat|health review"]),

"travel": (["Pehle tareekh aur budget pakka karo","Aane-jaane aur rukne ka kharch alag rakho","Zaroori dastavej ki photo phone mein rakho","Ek din khaali rakho aaram ke liye","Wapsi ka plan pehle banao"],
 "Ticket/hotel ki keemat badalti hai; booking se pehle khud jaancho. Anjaan link par payment mat karo.",
 ["Trip Plan|yatra ka naksha|trip itinerary",
  "Train Jaankari|rail yatra ki taiyaari|train checklist",
  "Bus Yatra|bus safar plan|bus plan",
  "Hotel Chunna|rukne ki jagah|hotel shortlist criteria",
  "Budget Trip|kam kharch yatra|budget plan",
  "Packing List|samaan ki list|packing checklist",
  "Delhi Ghumna|Delhi darshan|delhi day plan",
  "Pahad Trip|pahadi yatra|hill trip plan",
  "Dharmik Yatra|teerth yatra taiyaari|yatra plan",
  "Gaon Jana|gaon ki yatra|village trip plan",
  "Solo Travel Safety|akele safar suraksha|safety checklist",
  "Family Trip|parivaar ke saath|family itinerary",
  "Khana Khoj Yatra|safar mein khana|food stops plan",
  "Map Route|raasta samajhna|route summary",
  "Ticket Refund Samjho|refund ke niyam|refund guide",
  "Luggage Kam|halka saaman|light packing list",
  "Photo Spots|tasveer ki jagah|photo spot list",
  "Local Transport|sthaniya sawari|transport guide",
  "Travel Kharch Hisab|safar kharch ginna|trip expense sheet",
  "Emergency Yatra|mushkil mein madad|emergency card"]),

"home-family": (["Ghar ke kaam list mein likho","Har kaam ka din tay karo","Samaan khatm hone se pehle list banao","Chhote kaam turant niptao","Hafte mein ek din bada saaf-safai"],
 "Bijli/gas ke kaam mein savdhani; bada kaam mistri se karwao.",
 ["Ghar Safai Plan|safai ka calendar|cleaning schedule",
  "Rashan List|mahine ka rashan|grocery list",
  "Bijli Bill Kam|bijli bachat|power-saving tips",
  "Paani Bachat|paani ki bachat|water-saving plan",
  "Kitchen Organize|rasoi sajana|kitchen layout",
  "Kapde Dhona|kapdon ki dekhbhaal|laundry routine",
  "Bachche Padhai Ghar|ghar par padhai mahaul|study corner plan",
  "Buzurg Dekhbhaal|bado ki seva|care checklist",
  "Mehmaan Taiyaari|mehmaan nawazi|guest plan",
  "Tyohar Taiyaari|tyohar ka plan|festival checklist",
  "Ghar Budget|ghar kharch|home budget",
  "Mistri Bulana|kaam karwana|mistri checklist",
  "Rent Samjho|kiraya aur samjhota|rent guide",
  "Ghar Shift|ghar badalna|shifting plan",
  "Pooja Samaan|pooja ki list|pooja checklist",
  "Pet Dekhbhaal|paltu jaanwar|pet care routine",
  "Baag Baani|ghar ke paudhe|plant care plan",
  "Chhat Barsaat|barsaat taiyaari ghar|monsoon home checklist",
  "Suraksha Ghar|ghar ki suraksha|home safety list",
  "Parivaar Calendar|ghar ke din yaad|family calendar"]),

"communication": (["Baat saaf aur chhoti rakho","Pehle suno, phir jawab do","Gusse mein message mat bhejo","Zaroori baat likhit mein rakho","Ant mein agla kadam batao"],
 "Kisi ko dhamki/gali wala sandesh kabhi mat likho. Niji jaankari aage mat badhao.",
 ["WhatsApp Message Saaf|saaf sandesh likhna|message draft",
  "Email Lekhan|kaam ka email|email draft",
  "Maafi Maangna|galti par maafi|apology message",
  "Dhanyavaad Note|shukriya kehna|thank-you note",
  "Nimantran Sandesh|bulawa bhejna|invitation text",
  "Shikayat Patra|shikayat likhna|complaint letter",
  "Request Karna|vinamr maang|request message",
  "Na Kehna Seekho|mana karna bina bura lage|decline message",
  "Meeting Baat|baithak mein bolna|talking points",
  "Phone Call Taiyaari|call se pehle sochna|call script",
  "Interview Baat|saakshatkaar jawab|interview answers",
  "Public Speaking|logo ke saamne bolna|speech outline",
  "Speech Lekhan|bhashan likhna|speech draft",
  "Birthday Wish|janmdin badhai|wish messages",
  "Condolence Sandesh|dukh mein saath|condolence message",
  "Negotiation Baat|mol-bhaav baatcheet|negotiation script",
  "Feedback Dena|sudhar ki baat kehna|feedback draft",
  "Feedback Lena|aalochan sunna|feedback plan",
  "Group Message|samuh ko sandesh|group announcement",
  "Formal Patra|aupcharik patra|formal letter"]),

"data-spreadsheets": (["Pehle column ke naam tay karo","Ek row = ek record rakho","Formula likhne se pehle hisaab samjho","Galti jaanchne ke liye total milao","File ki copy surakshit rakho"],
 "Niji data (phone, paisa) share karne se pehle socho; sheet kise dikh rahi hai jaancho.",
 ["Excel Sheet Banana|hisaab ki sheet|spreadsheet plan",
  "Formula Samjho|sum/average seekho|formula examples",
  "Kharch Sheet|kharch ka hisaab|expense sheet",
  "Stock List|dukaan stock ginna|stock sheet",
  "Customer List|graahak suchi|customer sheet",
  "Sales Report|bikri report|sales summary",
  "Chart Banana|graph se samjhana|chart plan",
  "Data Saaf Karna|galat entry sudharna|cleaning steps",
  "Duplicate Dhoondhna|dohri entry|duplicate report",
  "Sort Filter|sajana chhantna|sort/filter guide",
  "Pivot Samjho|saar nikaalna|pivot guide",
  "CSV Samjho|csv file padhna|csv guide",
  "Google Sheet Share|sheet baantna|sharing steps",
  "Attendance Sheet|haazri ginna|attendance sheet",
  "Marks Sheet|ank suchi|marks sheet",
  "Loan Hisab Sheet|karz hisaab|loan sheet",
  "Price List Sheet|daam suchi|price list",
  "Survey Data|sarvekshan saar|survey summary",
  "Backup Data|data surakshit|backup plan",
  "Report Dashboard|ek nazar report|dashboard plan"]),
})

DATA.update({
"design-creative": (["Pehle kaam ka maksad samjho","2-3 rang se zyada mat rakho","Bada text pehle padha jaye","Khaali jagah chhodo, bheed mat karo","Chhote size mein bhi jaancho"],
 "Dusre ka design/logo copy mat karo. Muft font/photo ka license dekho.",
 ["Poster Banana|poster ka naksha|poster layout",
  "Logo Vichaar|logo ke vichaar|logo concepts",
  "Rang Chunna|rang jodi|color palette",
  "Font Chunna|akshar chunna|font pairing",
  "Thumbnail Design|video thumbnail|thumbnail layout",
  "Banner Design|dukaan banner|banner layout",
  "Visiting Card|card ka design|card layout",
  "Menu Design|dhaba menu|menu layout",
  "Price Tag|daam tag|tag design",
  "Social Post Design|post ki sajawat|post layout",
  "Photo Sudhar|photo behtar karna|photo edit steps",
  "Background Hatana|photo background|bg removal steps",
  "Collage Banana|tasveeron ka sangrah|collage plan",
  "Invitation Design|nimantran card|invite layout",
  "Certificate Design|praman patra|certificate layout",
  "T-Shirt Print|kapde par design|print design brief",
  "Sticker Design|sticker banana|sticker concepts",
  "Wallpaper Banana|phone wallpaper|wallpaper design",
  "Presentation Design|slide sajawat|slide template plan",
  "Brand Kit|dukaan ki pehchan|brand kit sheet"]),

"audio-music": (["Shant jagah record karo","Phone munh se ek haath door rakho","Ek baar sun kar galti pakdo","Awaaz saaf, music halka rakho","File ka naam saaf rakho"],
 "Copyrighted gaana bina ijazat mat use karo. Kisi ki awaaz ki nakal dhokhe ke liye kabhi nahi.",
 ["Voice Recording|saaf awaaz record|recording checklist",
  "Podcast Plan|podcast shuru karna|podcast plan",
  "Audio Edit Basics|awaaz kaatna jodna|edit steps",
  "Background Shor Kam|shor ghataana|noise fix steps",
  "Music Chunna Video|video ke liye dhun|music shortlist criteria",
  "Jingle Vichaar|chhoti dhun|jingle brief",
  "Kahani Sunana|audio kahani|narration script marks",
  "Interview Record|baatcheet record|interview audio plan",
  "Ringtone Banana|apni ringtone|ringtone steps",
  "Volume Barabar|awaaz ka star|loudness guide",
  "Subtitle Audio Se|awaaz se upshirshak|subtitle workflow",
  "Gaana Seekho|gaana abhyaas|singing practice plan",
  "Harmonium Basics|saaz ki buniyad|practice plan",
  "Tabla Taal|taal samajhna|taal practice",
  "Bhajan List|bhajan sangrah|bhajan playlist",
  "Old Songs Khoj|purane gaane dhoondhna|song shortlist",
  "Audio File Chhota|file size ghataana|compression steps",
  "Mic Test|mic jaanchna|mic test script",
  "Live Audio Setup|live awaaz setup|setup checklist",
  "Audio Kahani Series|series ki yojana|audio series plan"]),

"translation-language": (["Pehle poora matlab samjho","Shabd nahi, bhaav badlo","Naam aur number jaanch lo","Padhkar dekho natural lagta hai ya nahi","Mushkil shabd ki list banao"],
 "Kanooni/medical kagaz ka anuvaad expert se jaanchwao; galti mehngi pad sakti hai.",
 ["Hindi English Anuvaad|hindi se english|translation",
  "English Hindi Anuvaad|english se hindi|translation",
  "Hinglish Saaf|hinglish ko saaf karna|cleaned text",
  "Devanagari Roman|lipi badalna|transliteration",
  "Roman Devanagari|roman se hindi lipi|transliteration",
  "Subtitle Anuvaad|upshirshak badalna|translated subtitles",
  "Form Bharna English|angrezi form samajhna|form guide",
  "Letter Anuvaad|patra badalna|translated letter",
  "Shabd Suchi|roz ke shabd|vocabulary list",
  "Muhavare Samjho|muhavare ka matlab|idiom guide",
  "Bhasha Abhyaas Roz|roz abhyaas|daily practice",
  "Uchchaaran Sudhar|bolna saaf karna|pronunciation drills",
  "Vyakaran Basics|vyakaran buniyad|grammar notes",
  "Kahani Anuvaad|kahani dusri bhasha|translated story",
  "Caption Anuvaad|social caption badalna|translated caption",
  "Menu Anuvaad|menu badalna|translated menu",
  "Notice Anuvaad|soochna badalna|translated notice",
  "Sawaal Jawab English|angrezi mein jawab|english answers",
  "Boli Samjho|kshetriya boli|dialect notes",
  "Bhasha Test|bhasha jaanch|language quiz"]),

"security-authorized": (["Sirf apne account/site ya likhit ijazat wale program par test karo","Scope dhyaan se padho, bahar mat jao","Ek samay mein ek jaanch, record rakho","Asli user ka data kabhi mat chhuo","Milaa to saaf report likho, saboot ke saath"],
 "Bina ijazat kisi system mein ghusna apradh hai. Ye skills sirf apne ya authorized bug-bounty scope ke liye hain.",
 ["Bug Bounty Shuruaat|program chunna|program shortlist",
  "Scope Padhna|niyam samajhna|scope summary",
  "Apna Account Test|apne account ki jaanch|test checklist",
  "IDOR Samjho|adhikar jaanch apne data par|idor explainer",
  "XSS Samjho|script ghusna samjho|xss explainer",
  "Password Suraksha|majboot password|password guide",
  "2FA Lagana|do kadam suraksha|2fa setup steps",
  "Phishing Pehchan|nakli link pehchanna|phishing checklist",
  "Report Likhna Bug|bug report|report draft",
  "CVSS Samjho|khatre ka star|cvss explainer",
  "Recon Apni Site|apni site ki jaankari|recon checklist",
  "API Suraksha Basics|api suraksha|api checklist",
  "Session Samjho|login session|session explainer",
  "File Upload Jaanch|apni site par upload|upload checklist",
  "Rate Limit Samjho|baar-baar try rokna|rate-limit explainer",
  "Account Recovery|khata wapas paana|recovery steps",
  "Privacy Settings|nijta setting|privacy checklist",
  "Backup Suraksha|backup surakshit|backup plan",
  "WiFi Suraksha|ghar wifi|wifi checklist",
  "Ethics Hacker|imaandaar niyam|ethics sheet"]),

"legal-admin": (["Kagaz ki photo aur copy dono rakho","Tareekh aur number note karo","Form bharne se pehle nirdesh padho","Raseed hamesha lo","Samajh na aaye to daftar/expert se poochho"],
 "Ye kanooni salah nahi hai. Bade mamle mein vakil se salah lo. Jhootha kagaz kabhi mat banao.",
 ["Aadhaar Sudhar|aadhaar mein badlav|correction steps",
  "PAN Card Kaam|pan banana/sudhar|pan guide",
  "Voter ID|matdata pehchan|voter id steps",
  "Ration Card|rashan card jaankari|ration guide",
  "Bank KYC|kyc kagaz|kyc checklist",
  "Rent Agreement Samjho|kiraya samjhota|agreement summary",
  "Police Complaint Likho|shikayat darj|complaint draft",
  "Consumer Shikayat|graahak shikayat|consumer complaint",
  "RTI Samjho|jaankari ka adhikar|rti guide",
  "Court Date Note|tareekh yaad rakhna|court diary template",
  "Property Kagaz|zameen kagaz samajhna|document checklist",
  "Bijli Connection|bijli ke kaam|connection steps",
  "Paani Connection|paani ke kaam|connection steps",
  "Driving License|license banana|license steps",
  "Passport Taiyaari|passport kagaz|passport checklist",
  "Janm Praman|janm praman patra|certificate steps",
  "Aay Praman|aay praman patra|income certificate steps",
  "Jati Praman|jati praman patra|certificate steps",
  "Scholarship Form|chhatravritti form|form checklist",
  "Sarkari Form Bharna|form bharne ki jaanch|form checklist"]),
})

DATA.update({
"career-jobs": (["Apni skill saaf shabdon mein likho","Har naukri ke liye resume thoda badlo","Sach likho, badha-chadha kar nahi","Interview se pehle company jaano","Har application ka record rakho"],
 "Naukri ke naam par paisa maangne walo se bacho. Jhootha anubhav kabhi mat likho.",
 ["Resume Banana|resume taiyaar|resume draft",
  "Cover Letter|saath patra|cover letter",
  "Interview Taiyaari|sawaal abhyaas|interview Q&A",
  "Job Khojna|naukri dhoondhna|job shortlist",
  "LinkedIn Profile|profile sajana|profile draft",
  "Skill Seekhna Kaam|kaam ki skill|skill plan",
  "Salary Baat|vetan par baat|salary script",
  "Internship Khoj|prashikshan khojna|internship list",
  "Freelance Shuruaat|freelance pehla kadam|start plan",
  "Portfolio Banana|kaam dikhana|portfolio plan",
  "Email Job Apply|email se aavedan|application email",
  "Walkin Taiyaari|seedha interview|walk-in checklist",
  "Govt Job Taiyaari|sarkari naukri|exam plan",
  "Typing Job|typing ka kaam|typing plan",
  "Data Entry Samjho|data entry kaam|job explainer",
  "Sales Job Skills|bikri ka kaam|sales basics",
  "Customer Support Skills|graahak seva|support scripts",
  "Work From Home Jaanch|ghar baithe kaam asli|scam checklist",
  "Promotion Taiyaari|tarraki ki baat|promotion case",
  "Career Badlav|kaam badalna|career switch plan"]),

"shopping-consumer": (["Zaroorat aur budget pehle tay karo","Daam 2-3 jagah milao","Review mein taareekh aur photo dekho","Return niyam padh lo","Bill hamesha rakho"],
 "Anjaan link/QR par payment mat karo. Bahut sasta matlab aksar dhokha.",
 ["Phone Chunna|mobile chunna|phone shortlist",
  "Laptop Chunna|laptop chunna|laptop shortlist",
  "TV Chunna|tv chunna|tv criteria",
  "Fridge Chunna|fridge chunna|fridge criteria",
  "Kapde Size|size samajhna|size guide",
  "Jute Chunna|joote chunna|shoe criteria",
  "Online Order Safety|online kharid suraksha|safety checklist",
  "Return Refund|wapas karna|return steps",
  "Warranty Samjho|guarantee niyam|warranty guide",
  "Sale Jaanch|chhoot asli hai|sale analysis",
  "Coupon Use|coupon lagana|coupon steps",
  "EMI Kharid Samjho|kist par kharid|emi explainer",
  "Dukaan Mol Bhaav|mol bhaav karna|bargaining tips",
  "Second Hand Jaanch|purani cheez jaanchna|used-item checklist",
  "Bike Scooter Chunna|do pahiya chunna|vehicle criteria",
  "Cycle Chunna|cycle chunna|cycle criteria",
  "Kitchen Samaan|rasoi saaman chunna|kitchen list",
  "Bachche Samaan|bachcho ka saaman|kids list",
  "Gift Ideas|tohfa vichaar|gift list",
  "Price History Dekho|daam ka itihaas|price note"]),

"personal-growth": (["Ek chhota badlav chuno","Roz ka record rakho","Galti ko sabak banao, bojh nahi","Achhe logo ki sangat rakho","Mahine mein ek baar peeche dekho"],
 "Khud ko dusro se tolna band karo; apni raftaar hi sahi hai. Man bahut bhaari ho to apno/doctor se baat karo.",
 ["Aadat Banana|nayi aadat|habit plan",
  "Buri Aadat Chhodna|aadat todna|quit plan",
  "Confidence Badhana|aatmavishwas|confidence exercises",
  "Bolna Seekho|saaf bolna|speaking drills",
  "Gussa Sambhalna|gussa kam karna|calm plan",
  "Samay Ki Kadar|samay bachaana|time plan",
  "Padhne Ki Aadat|roz padhna|reading habit",
  "Likhne Ki Aadat|roz likhna|writing habit",
  "Diary Likhna|roz ka lekha|diary template",
  "Lakshya Tay|goal chunna|goal sheet",
  "Dar Se Ladna|darr kam karna|fear plan",
  "Dost Banana|naye dost|friendship tips",
  "Parivaar Samay|ghar walo ko samay|family time plan",
  "Maafi Aur Bhoolna|man halka karna|forgiveness note",
  "Shukr Ada|dhanyavaad ki aadat|gratitude list",
  "Mobile Se Doori|phone kam karna|phone plan",
  "Subah Jaldi Uthna|jaldi uthna|wake-up plan",
  "Safai Aadat|aaspas saaf|tidy routine",
  "Paise Ki Aadat|bachat aadat|money habit",
  "Saal Ka Review|saal peeche dekho|year review"]),

"tech-devices": (["Pehle restart karke dekho","Setting badalne se pehle note karo","Zaroori photo/data ka backup rakho","Anjaan app mat lagao","Update samay par karo"],
 "OTP/password kisi ko mat do, chahe woh bank/company ka naam le.",
 ["Phone Slow Fix|phone dheema|speed fix steps",
  "Storage Khali|jagah banana|storage cleanup",
  "WhatsApp Storage|whatsapp bhar gaya|cleanup steps",
  "Photo Backup|tasveer surakshit|backup plan",
  "Password Manager|password sambhalna|manager setup",
  "App Permission|ijazat jaanchna|permission checklist",
  "WiFi Problem|wifi nahi chal raha|wifi fix steps",
  "Printer Setup|printer jodna|printer steps",
  "Bluetooth Jodna|bluetooth jodna|pairing steps",
  "Screen Record|screen record karna|record steps",
  "PDF Banana|pdf banana|pdf steps",
  "PDF Chhota|pdf size ghataana|compress steps",
  "Photo Scan|kagaz scan|scan steps",
  "Email Setup|email banana|email setup guide",
  "Google Account Safety|khata suraksha|safety checklist",
  "Phone Chori Taiyaari|phone kho jaye to|lost-phone plan",
  "Data Transfer|naye phone mein data|transfer steps",
  "Battery Bachat|battery lambi|battery tips",
  "Update Samjho|update kyun|update guide",
  "Computer Slow Fix|computer dheema|pc fix steps"]),

"ai-agent-ops": (["Kaam ko saaf shabdon mein batao","Pehle chhota test, phir bada kaam","Natija jaancho, andha bharosa nahi","Galti mile to niyam sudharo","Achha prompt save kar lo"],
 "Agent ko password/OTP kabhi mat do. Paisa ya publish wala kaam hamesha khud jaancho.",
 ["Prompt Likhna|achha nirdesh|prompt draft",
  "Agent Memory|yaad rakhwana|memory note",
  "Agent Personality|agent ka swabhav|personality file",
  "Skill Chunna|sahi skill lagana|skill choice",
  "Kaam Todo Agent|bada kaam baantna|task breakdown",
  "Natija Jaanch|jawab jaanchna|verification checklist",
  "Galti Sudhar Agent|agent sudharna|fix notes",
  "Roz Ka Agent Kaam|roz ke kaam|daily agent routine",
  "Agent Se Likhwana|lekhan karwana|writing brief",
  "Agent Se Research|khoj karwana|research brief",
  "Agent Se Code|code likhwana|code brief",
  "Agent Se Plan|yojana banwana|planning brief",
  "Voice Agent|bolkar kaam|voice workflow",
  "File Agent|files sambhalna|file workflow",
  "Reminder Agent|yaad dilana|reminder setup",
  "Summary Agent|saar nikaalna|summary brief",
  "Data Agent|data samjhana|data brief",
  "Suraksha Agent|agent suraksha|safety rules",
  "Nayi Skill Banana|apni skill likhna|skill draft",
  "Agent Review Hafta|hafte ka review|agent review"]),
})



# --- v2.0: 300 nayi best skills (har category mein 12 aur; 25x32=800).
# Purani 500 ke slug bilkul wahi hain — chaining/feedback/stats nahi
# toot-te. Nayi skills ko bhi poori round 1-3 gehrai milti hai kyunki
# body generator ke per-category data se banti hai.
NEW_SKILLS = {
"hindi-writing": [
  "Gaon Setting Detail|gaon gali chaupal khet ki asli jeevant detail|10 setting details aur 1 namuna paragraph",
  "Lok Katha Twist|purani lok katha ko naye mod ke saath sunana|3 twist version aur chuna hua outline",
  "Phone Call Scene|phone par baatcheet se raaz aur tanav banana|poora call scene samvaad ke saath",
  "Flashback Jodna|beete kal ka scene bina pathak ko uljhaye jodna|flashback entry exit aur scene draft",
  "Rahasya Sanket Bichhana|clue pehle bichhana taaki ant vishwas yogya lage|5 sanket aur unka khulasa naksha",
  "Samvaad Takraar Scene|jhagde wale samvaad mein dono paksh mazboot rakhna|takraar scene aur har kirdaar ka tark",
  "Chuppi Wala Pal|bina bole bhaav dikhane wala khamosh pal likhna|3 chuppi wale pal aur unka asar",
  "Mausam Mood Setting|baarish garmi kohra se scene ka mood banana|mausam varnan ke 5 namune",
  "Kirdaar Naamkaran|kirdaar ke swabhaav aur kshetra se milta naam chunna|15 naam arth ke saath",
  "Devanagari Shuddhi Check|matra anusvaar aur vartani ki galtiyan pakadna|sudhaara hua paath aur galti soochi",
  "Dohrate Shabd Badlo|baar baar aane wale shabdon ke behtar vikalp dena|shabd vikalp talika aur sudhaara paragraph",
  "Bachcha Kirdaar Awaz|bachche ki masoom boli bina nakal ke likhna|bachcha samvaad ke 8 namune",
 ],
"youtube-video": [
  "Thumbnail Chehra Expression|thumbnail par chehre ka bhaav aur rang virodh|3 expression vikalp aur rang salah",
  "End Screen Plan|video ke ant se agle video par darshak bhejna|end screen naksha aur bolne wali line",
  "Chapter Timestamp Banana|lambe video ke hisse aur samay chinh banana|timestamp soochi description ke liye taiyaar",
  "Playlist Sajana Order|playlist ka kram taaki darshak ruk kar dekhe|playlist kram aur har video ki wajah",
  "Premiere Launch Plan|premiere se pehle aur dauraan ki taiyaari|premiere checklist aur chat sandesh",
  "Shorts Loop Ending|shorts ka ant shuruaat se jodkar dobara chalana|3 loop ending line",
  "Video Idea Parkho|idea par search maang aur pratiyogita jaanchna|idea score card aur faisla",
  "Script Samay Ginti|shabdon se video ki lambai ka sahi andaaz|shabd ginti aur minute ka hisaab",
  "Background Music Level|sangeet ko awaz ke neeche sahi star par rakhna|volume star aur ducking setting",
  "Mobile Shoot Setup|phone se saaf video ke liye roshni aur kona|shoot setup soochi aur frame namuna",
  "Monetisation Shartein Samjho|YouTube partner program ki shartein aasan bhasha mein|shartein soochi aur apni pragati jaanch",
  "Sponsor Pitch Chhota|chhote channel ke liye brand ko pitch bhejna|pitch sandesh aur rate prastaav",
 ],
"instagram-social": [
  "Reel Cover Design|profile grid mein saaf dikhne wala reel cover|cover text aur design brief",
  "Story Sequence Kahani|paanch story mein chhoti kahani ya prastaav|5 story ka kram aur shabd",
  "Broadcast Channel Post|broadcast channel ke liye khaas sandesh likhna|7 din ke broadcast sandesh",
  "Save Wala Reel|log save karein aisi checklist wali reel banana|save yogya reel script aur cover line",
  "Share Wala Reel|dost ko bhejne layak relatable reel banana|5 share trigger vichaar aur script",
  "Bina Chehra Reel|bina chehra dikhaye reel ke format chunna|7 faceless format aur pehli reel script",
  "Customer Review Post|grahak ki raay ko bharose wale post mein badalna|review post shabd aur design brief",
  "Before After Reel|pehle aur baad ka badlav asardar dikhana|before after script aur shot soochi",
  "Question Sticker Jawab|story sawal sticker ke jawab dilchasp banana|10 sawal jawab ke namune",
  "Account Suraksha Check|instagram khata hack se bachane ki jaanch|suraksha checklist aur setting steps",
  "Reach Girna Kaaran|reach achanak girne ki wajah dhoondhna|kaaran jaanch soochi aur sudhaar plan",
  "Naya Account Shuruaat|shunya follower se pehle nau post ki yojana|9 post ka naksha aur bio salah",
 ],
"freelance-business": [
  "Fiverr Gig Tasveer|gig tasveer par bade akshar aur saaf vaada|tasveer shabd aur design brief",
  "Gig FAQ Likho|khariddaar ke aam sawalon ke pehle se jawab|6 FAQ sawal jawab",
  "Buyer Requirement Form|order shuru hone se pehle sahi jaankari maangna|requirement sawalon ki soochi",
  "Extra Gig Addon|gig ke saath extra seva jodkar kamai badhana|3 addon vichaar aur daam",
  "Custom Offer Banana|khaas grahak ke liye alag prastaav bhejna|custom offer sandesh taiyaar",
  "Order Late Sambhalo|der hone par grahak ko shaant rakhna|maafi sandesh aur nayi samay seema prastaav",
  "Mushkil Client Sambhalo|gusse ya zid wale grahak se shaant baatcheet|3 jawab ke namune har sthiti ke liye",
  "Advance Payment Baat|seedhe grahak se peshgi maangne ki baat|peshgi prastaav sandesh aur shartein",
  "Cold DM Client|naye grahak ko pehla sandesh bina spam lage|3 cold DM namune alag grahak ke liye",
  "Test Kaam Shartein|muft namuna aur paid trial ki seema tay karna|trial shartein aur mana karne ka sandesh",
  "Kharab Review Jawab|buri rating par vinamr aur peshevar jawab|review jawab ke 3 namune",
  "Gig Rank Girna|gig impression girne ki wajah aur ilaaj|jaanch soochi aur 7 din sudhaar plan",
 ],
"bolosite-shop-marketing": [
  "Bolke Site Banana|dukaandaar ko bolkar website banana sikhana|bolne ke 5 namuna vaakya",
  "Pehle 12 Product|muft yojana ke liye sabse bikne wale product chunna|12 product soochi aur photo salah",
  "Dukaan Naam Tagline|dukaan ke naam ke saath yaadgaar tagline|10 tagline vikalp",
  "WhatsApp Order Sandesh|website se aane wale order sandesh ko samjhana|order sandesh namuna aur jawab",
  "UPI QR Lagana|dukaan par UPI QR sahi jagah aur sahi tareeke se|QR lagane ke steps aur jaanch",
  "Rate List Sajana|rate list ko shreni ke hisaab se saaf sajana|saji hui rate list ka dhaancha",
  "Purana Customer Jagana|purane grahak ko website link ke saath bulana|3 jagane wale WhatsApp sandesh",
  "Naya Stock Ghoshna|naya maal aane ki ghoshna website aur status par|ghoshna copy ke 3 namune",
  "Medical Store Angle|dawai dukaan ke liye bharosa aur samay angle|medical reel script aur page copy",
  "Coaching Class Angle|coaching ke liye batch aur fees jaankari angle|coaching reel script aur page copy",
  "Gym Fitness Angle|gym ke liye trial aur mahina fees angle|gym reel script aur page copy",
  "Google Review Maangna|khush grahak se Google review vinamrata se maangna|review maangne ke 3 sandesh",
 ],
"coding": [
  "Terminal Command Basics|terminal mein file folder ke buniyadi command|command soochi aur abhyaas kaam",
  "Error Message Samjho|traceback padhkar galti ki line pakadna|error ka arth aur sudhaar steps",
  "List Dictionary Samjho|python list aur dictionary ka sahi istemal|namuna code aur abhyaas sawal",
  "CSV Data Saaf|csv file ke khaali aur dohre record saaf karna|saaf data aur python script",
  "PDF Se Text|pdf se paath nikaalkar file mein rakhna|text file aur nikaalne ki script",
  "Image Resize Script|tasveeron ka aakaar ek saath badalna|resize script aur setting vikalp",
  "Password Env Rakho|rahasya kunji code se bahar env file mein rakhna|env setup steps aur suraksha jaanch",
  "Mobile Friendly Page|web page ko phone par sahi dikhana|responsive css aur jaanch soochi",
  "Dark Mode Toggle|website mein andhera ujala mode badalna|toggle code aur rang setting",
  "QR Code Banana|link ya UPI ke liye QR tasveer banana|QR banane ki script aur namuna",
  "Hindi Text Unicode|code mein Devanagari paath sahi sambhalna|unicode salah aur namuna code",
  "Ollama Local Chalana|apne computer par muft sthaniya AI model chalana|install steps aur pehla parikshan",
 ],
"web-research": [
  "Search Operator Trick|search operator se sahi parinaam jaldi paana|operator soochi aur namuna khoj",
  "Photo Asliyat Check|viral tasveer purani ya badli hui hai jaanchna|tasveer jaanch steps aur nishkarsh",
  "Nakli Website Pehchan|dhokha dene wali website ke sanket pakadna|jaanch soochi aur jokhim report",
  "Sarkari Website Pehchan|asli sarkari website aur nakli mein antar|pehchan ke sanket aur sahi link jaanch",
  "Mandi Bhav Dekho|fasal ka mandi bhaav sahi srot se jaanna|bhaav talika aur srot link",
  "Scholarship Khoj India|chhatra ke liye upyukt chhatravritti dhoondhna|chhatravritti soochi aur antim tithi",
  "College Admission Khoj|college course fees aur pravesh shartein khojna|college tulna talika",
  "Mobile Phone Chuno|budget mein sahi phone visheshataon se chunna|phone tulna aur sifarish",
  "Tender Jaankari Khoj|sarkari tender ki shartein aur tithi khojna|tender saar aur aavedan steps",
  "Franchise Jaankari Check|franchise prastaav ke daave aur kharch jaanchna|jaanch report aur sawal soochi",
  "Interview Sawal Research|mehmaan ya vyakti par pehle khoj karke sawal banana|10 sawal aur prishthbhoomi note",
  "Purani Khabar Tarikh|viral khabar ki asal tarikh aur sandarbh jaanchna|tarikh jaanch steps aur nishkarsh",
 ],
"productivity": [
  "Seema Tay Karo|kaam aur niji samay ki seema saaf rakhna|seema niyam aur batane ke 5 vaakya",
  "Kaam Baantna Seekho|kaam dusron ko saunpkar bojh halka karna|baantne yogya kaam soochi aur sandesh",
  "Do Minute Niyam|chhote kaam turant niptaakar soochi saaf rakhna|do minute kaam soochi aur aaj ka plan",
  "Dimag Khali Karo|sare uljhe vichaar kagaz par utaarkar saaf karna|brain dump aur shreni bandh soochi",
  "Bijli Net Band Plan|bijli ya internet jaane par kaam jaari rakhna|offline backup plan aur kaam soochi",
  "Ghar Se Kaam|ghar se kaam mein seema aur dhyaan banana|ghar kaam dincharya aur niyam",
  "Ek Kaam Ek Samay|ek samay par ek kaam karke galti ghataana|single task plan aur phone niyam",
  "Mahina Lakshya Review|mahine ke lakshya ki pragati imaandari se jaanchna|mahina review report aur agla kadam",
  "Rukawat Pehle Socho|kaam shuru se pehle sambhav rukawat sochna|rukawat soochi aur bachav upaay",
  "Aadat Jodna Trick|nayi aadat purani aadat ke saath jodna|aadat jodi aur 7 din parikshan",
  "Kaam Shuru Mushkil|talne wale kaam ko paanch minute se shuru karna|shuruaat ke 3 chhote kadam",
  "Safar Mein Kaam|yatra ke samay halka kaam niptaane ki yojana|safar kaam soochi aur offline taiyaari",
 ],
"money-finance": [
  "Credit Card Samjho|credit card ke fayde jokhim aur bill chakr|card istemal niyam aur jaanch soochi",
  "CIBIL Score Sudharo|credit score girne ke kaaran aur sudhaar|score sudhaar ke kadam aur samay rekha",
  "FD RD Samjho|fixed deposit aur recurring deposit mein antar|tulna talika aur byaaj hisaab",
  "PPF Khata Samjho|PPF khaate ke niyam aur lambi bachat|PPF saar aur jama yojana",
  "Sona Kharid Samajh|sone ke zevar mein making charge aur shuddhta|kharid jaanch soochi aur hisaab",
  "Subscription Band Karo|bhoole hue subscription dhoondhkar band karna|subscription soochi aur bachat hisaab",
  "Loan App Khatra|turant loan app ke jaal aur byaaj jokhim|khatra sanket soochi aur surakshit vikalp",
  "Committee Paisa Samjho|mohalle ki committee ke fayde aur jokhim|committee hisaab aur savdhani soochi",
  "Salary Slip Samjho|vetan parchi ke katauti aur bhatte samajhna|slip ka hisaab saral bhasha mein",
  "Term Insurance Chuno|parivaar ke liye sahi beema raashi chunna|raashi hisaab aur chunav jaanch",
  "Health Insurance Claim|aspataal kharch ka claim sahi tareeke se|claim dastavej soochi aur steps",
  "Nominee Update Karo|bank aur beema mein nominee sahi rakhna|nominee jaanch soochi aur steps",
 ],
"learning-study": [
  "NCERT Chapter Samjho|NCERT kitab ke chapter ko line-dar-line saral Hinglish mein todna, mushkil shabd aur udaharan ke saath|chapter ka saral saar + 10 mahatvapurna bindu",
  "Board Answer Lekhan|board pariksha mein lambe jawab ki bhoomika, bindu aur nishkarsh wali rachna se number badhana|ek model jawab ka dhaancha + samay vibhajan",
  "Diagram Label Practice|jeev-vigyaan aur bhautik ke diagram ki saaf drawing aur sahi label yaad karna|5 diagram ki label suchi + abhyaas kram",
  "Formula Chart Banana|ganit aur vigyaan ke formula ko vishay-vaar deewar chart mein sajana|formula chart ka khaaka + roz dohrane ka kram",
  "Current Affairs Roz|roz ke samachar ko pariksha ke liye chhote binduon mein chhantna aur sangrah karna|7 din ki current affairs diary ka format",
  "English Bolchaal Roleplay|dukaan, station aur office jaise mahaul mein English bolne ka roleplay abhyaas|3 roleplay sanvaad + sudhaar bindu",
  "Reasoning Puzzle Practice|SSC aur bank pariksha ke baithak-kram aur disha wale tark puzzle suljhana|10 puzzle abhyaas + hal ki vidhi",
  "Coding Logic Seekho|bina computer ke kram, shart aur dohraav samajhkar program ki soch banana|5 tark abhyaas + flowchart khaaka",
  "Spelling Sudhar Drill|English shabdon ki aam vartani galtiyon ko samooh banakar yaad karna|50 shabd ki drill suchi + khud jaanch",
  "School Project File|school project file ke liye vishay, samagri, chart aur prastuti ka kram banana|project file ki suchi + prishth kram",
  "Olympiad Taiyaari|olympiad ke tark aur ganit prashnon ke pattern par abhyaas yojana|4 hafte ka abhyaas calendar + vishay suchi",
  "Viva Jawab Taiyaari|practical viva mein prayog, upkaran aur parinaam par sawaalon ke chhote jawab|20 sambhaavit viva sawaal-jawab",
 ],
"health-habits": [
  "Chai Coffee Santulan|din bhar chai coffee ki matra aur samay ki aadat par nazar rakhna, jaankari ke liye|chai coffee dincharya suchi + kam karne ke kadam",
  "Sugar Kam Aadat|mithaas, cold drink aur packet khane mein chhupi cheeni pehchanna aur aadat ghatana|7 din sugar kam karne ki suchi",
  "Sasta Protein Thali|dal, chana, soya aur doodh se kam kharch protein wali thali ki jaankari|sasta protein thali vikalp suchi",
  "Desk Stretch Break|lambi baithak ke beech gardan, kandhe aur kalaai ke halke stretch ka viram|5 minute desk stretch kram",
  "Subah Dhoop Aadat|subah ki halki dhoop mein sair aur dincharya ki samanya jaankari, ilaaj ka daava nahi|subah dhoop sair ki aadat suchi",
  "Pairon Ki Dekhbhaal|pair dhona, nakhun kaatna aur sahi joote chunne ki roz ki safai aadat|pair dekhbhaal ki saptahik suchi",
  "Baal Twacha Routine|baal aur twacha ki saral safai aadat aur tez utpaadon se savdhani ki jaankari|saral baal twacha dincharya suchi",
  "Vaccine Record Sambhal|parivaar ke teekakaran kagaz aur tareekh ko surakshit record mein rakhna|vaccine record ka khaaka + yaad suchi",
  "Period Aaram Plan|period ke dinon mein safai, aaram aur zaroori saaman ki taiyaari ki samanya jaankari|period aaram kit suchi + aaram dincharya",
  "Saans Dhyaan Abhyaas|dhire saans aur dhyaan kendrit karne ka saral abhyaas, man shant rakhne ki aadat|10 minute saans dhyaan kram",
  "Chashma Jaankari Record|chashme ke number, jaanch tareekh aur frame ki jaankari sambhal kar rakhna|chashma record card ka khaaka",
  "Kaan Earbuds Savdhani|earbuds ki awaaz, safai aur kaan mein kuch na daalne ki samanya savdhani|earbuds surakshit upyog suchi",
 ],
"travel": [
  "Pehli Flight Taiyaari|pehli hawai yatra mein airport pahunchna, check-in, suraksha jaanch aur boarding ka kram|airport kadam-dar-kadam suchi",
  "Samundar Kinara Trip|Goa, Puri ya Gokarna jaise tat par mausam, suraksha aur kinare ki gatividhi yojana|2 din ka tat yatra karyakram",
  "Weekend Paas Trip|sheher ke paas 2 din ki chhoti yatra ka raasta, rukna aur kharch chunna|weekend yatra karyakram + kharch anumaan",
  "Shaadi Yatra Plan|dusre sheher shaadi mein jaane ke kapde, uphaar, samay aur rukne ki taiyaari|shaadi yatra suchi + karyakram",
  "Tatkal Ticket Taiyaari|tatkal booking ke samay, pehchan kagaz aur vikalp train ki taiyaari|tatkal booking taiyaari suchi",
  "Hotel Checkin Savdhani|hotel pahunchkar kamra, saaf-safai, chhupa kharch aur pehchan kagaz jaanchna|check-in jaanch suchi + sawaal suchi",
  "Road Trip Gaadi|car road trip mein petrol, toll, vishraam aur gaadi jaanch ki yojana|road trip raasta + vishraam suchi",
  "Camping Raat Taiyaari|tent, roshni, khana aur raat ki suraksha ke saath camping taiyaari|camping saaman suchi + raat niyam",
  "Yatra Diary Banana|safar ke sthan, kharch, photo aur yaadon ko diary mein sajana|yatra diary ke 7 din ka khaaka",
  "Bachche Saath Safar|chhote bachchon ke saath train ya bus mein khana, khilone aur neend ki taiyaari|bachche safar kit suchi + samay kram",
  "Mela Utsav Yatra|mela aur sthaniya utsav mein bheed, samay aur suraksha ke saath ghumna|mela din karyakram + bheed savdhani suchi",
  "Hostel Dorm Chunna|yatra mein hostel dorm ki safai, locker, niyam aur sahyatri mahaul jaanchna|hostel chunav jaanch suchi",
 ],
"home-family": [
  "Fridge Khana Sambhal|fridge mein khana rakhne ka kram, bacha khana aur kharab hone ki tareekh par nazar|fridge sajawat + bacha khana suchi",
  "Almari Sajana|almari mein kapde mausam aur upyog ke hisaab se teh karke sajana|almari sajane ka kram + chhantni suchi",
  "Ghar Kagaz File|bijli bill, kiraya raseed aur pehchan kagaz ki nakal ko file mein sajana|ghar kagaz file ki suchi + khaaka",
  "Shaadi Ghar Taiyaari|ghar mein shaadi ke kaam parivaar mein baantna aur mehmaan vyavastha|shaadi kaam baant suchi + samay kram",
  "Janmdin Ghar Party|bachche ki janmdin party ghar par sajawat, khana aur khel ke saath|janmdin party karyakram + kharch suchi",
  "Gas Cylinder Savdhani|LPG cylinder booking, regulator jaanch aur gas leak par turant kadam|gas suraksha suchi + aapaat kadam",
  "Kachra Alag Karna|geela aur sookha kachra alag karna aur rasoi kachre se khaad banana|kachra alag karne ki ghar suchi",
  "Rang Rogan Plan|ghar rang karane ke rang, samagri aur mistri kharch ka anumaan|kamra-vaar rang yojana + kharch anumaan",
  "Chhota Kamra Sajawat|chhote kamre mein furniture, roshni aur jagah bachaane wali sajawat|kamra sajawat naksha + saaman suchi",
  "Padosi Sambandh Sudhar|padosi se shor, parking aur saajha jagah par shant samjhauta baat|padosi baatcheet ke bindu + samjhauta suchi",
  "Ghar Kaam Baantna|ghar ke roz ke kaam parivaar ke sadasyon mein baari-baari baantna|hafta bhar kaam baant chart",
  "Society Meeting Taiyaari|RWA baithak mein rakh-rakhaav, paani aur parking ke mudde uthana|baithak mudda suchi + bolne ke bindu",
 ],
"communication": [
  "Udhaar Wapas Maangna|dost ya rishtedaar se udhaar ki rakam bina sambandh bigaade wapas maangna|3 vinamr sandesh + baatcheet bindu",
  "Boss Se Chhutti|boss se chhutti maangne se pehle kaam saunpna aur tareekh spasht batana|chhutti aavedan sandesh + kaam saunp suchi",
  "Teacher Se Baat|mata-pita ka teacher se bachche ki pragati par shant baatcheet karna|teacher baithak sawaal suchi",
  "Customer Gussa Sambhalna|gusse graahak ki shikayat sunna, maafi aur hal prastaav shant lehje mein|customer shant karne ke 5 jawab",
  "Dost Jhagda Suljhana|dost se narazgi aur galatfehmi ko bina ilzaam baatcheet se suljhana|sulah baatcheet ka kram + sandesh",
  "Sawaal Poochhna Seekho|class ya baithak mein spasht aur kaam ka sawaal banana|10 achhe sawaal ke namune",
  "Apna Introduction Dena|30 second mein naam, kaam aur lakshya ke saath apna parichay dena|3 parichay namune alag mahaul ke liye",
  "WhatsApp Voice Note|chhota, saaf aur bindu-vaar voice note bhejna bina lambi bakbak|voice note ka khaaka + 3 namune",
  "Video Call Shishtachar|video call mein camera, mute, prishthbhoomi aur baari ka shishtachar|video call shishtachar suchi",
  "Tyohar Shubhkamna Sandesh|Diwali, Holi aur Eid par vyaktigat tyohar shubhkamna sandesh likhna|9 tyohar sandesh namune",
  "Kaam Update Dena|boss ya graahak ko kaam ki pragati, rukawat aur agla kadam batana|kaam update sandesh ka khaaka",
  "Galti Kabul Kaam|kaam par galti chhupaye bina batana aur sudhaar yojana prastaav karna|galti batane ka sandesh + sudhaar suchi",
 ],
"data-spreadsheets": [
  "VLOOKUP XLOOKUP Samjho|dusri suchi se naam ke aadhaar par daam ya number khojne wala formula|lookup formula namuna + galti sudhaar",
  "IF Condition Formula|shart ke hisaab se pass fail ya baki jaisa parinaam nikaalne wala formula|IF formula ke 5 namune",
  "Date Hisab Formula|do tareekhon ke beech din, umar aur due date nikaalne ka hisaab|tareekh formula namune + suchi",
  "Conditional Rang Format|baki rakam laal aur poora bhugtan hara dikhane wala swachalit rang niyam|conditional format niyam suchi",
  "Dropdown List Banana|sheet mein chunav suchi banakar galat entry rokna|dropdown banane ke kadam + namuna suchi",
  "Print Sheet Taiyaari|sheet ko kagaz par saaf chhaapne ke liye page, kinara aur shirshak set karna|print setting suchi + namuna kram",
  "Do Sheet Milana|do suchiyon ke naam aur rakam milakar antar dhoondhna|sheet milan report ka khaaka",
  "Kirana Udhaar Khata|kirana dukaan ke graahak udhaar, jama aur baki ka roz khata|udhaar khata sheet ka khaaka",
  "Coaching Fees Register|coaching ke chhatra fees, kist aur baki rakam ka register|fees register sheet ka khaaka",
  "Bijli Meter Hisab|meter reading se unit aur bijli bill ka anumaan nikaalna|bijli meter hisaab sheet ka khaaka",
  "Petrol Mileage Hisab|gaadi ke petrol, kilometer aur prati kilometer kharch ka hisaab|mileage hisaab sheet ka khaaka",
  "Doodh Hisab Khata|roz doodh ki matra, daam aur mahine ke bhugtan ka khata|doodh khata sheet ka khaaka",
 ],
"design-creative": [
  "Book Cover Design|kahani kitab ke cover par shirshak, tasveer aur lekhak naam ka santulan|book cover ke 3 khaake + rang sujhaav",
  "Shaadi Album Layout|shaadi album mein photo chunav, kram aur prishth sajawat|album prishth kram + photo chunav suchi",
  "Mehndi Design Vichaar|haath ke liye saral bel, jaali aur dulhan mehndi pattern vichaar|mehndi pattern suchi + abhyaas kram",
  "Rangoli Design Plan|tyohar rangoli ke aakaar, rang kram aur jagah ke hisaab se naksha|rangoli naksha + rang suchi",
  "Gift Packing Sajawat|uphaar ko kagaz, ribbon aur card se sundar bandhna|3 gift packing shaili + samagri suchi",
  "School Chart Design|school chart par bade akshar, tasveer aur bindu sajana|chart khaaka + akshar aakaar sujhaav",
  "Pamphlet Fold Design|teen hisse mein mudne wale pamphlet par jaankari ka kram sajana|pamphlet prishth kram + mukhya sandesh",
  "ID Card Design|school ya dukaan ke pehchan card par photo, naam aur number sajana|ID card khaaka + jaankari suchi",
  "Photo Calendar Design|parivaar photo wala saal calendar uphaar ke liye sajana|12 mahine photo chunav + khaaka",
  "Pencil Sketch Shuruaat|pencil se aakaar, chhaaya aur chehre ka saral sketch abhyaas|7 din sketch abhyaas kram",
  "Calligraphy Naam Lekhan|naam ko sajawati aksharon mein likhne ki shaili aur abhyaas|naam calligraphy ke 5 namune khaake",
  "Infographic Design Banana|ankdon aur jaankari ko tasveer aur binduon mein samjhane wala design|infographic khaaka + bindu kram",
 ],
"audio-music": [
  "Guitar Chords Shuruaat|guitar ke buniyadi chord aur ungli badalne ka abhyaas kram|5 chord abhyaas chart + gaana sujhaav",
  "Bansuri Abhyaas Shuruaat|bansuri pakadna, saans aur sargam ke sur nikaalne ka abhyaas|bansuri sargam abhyaas kram",
  "Raag Parichay Saral|raag ke sur, mood aur samay ko saral bhasha mein pehchanna|5 raag parichay suchi + sunne ka kram",
  "Lok Geet Sangrah|alag kshetra ke lok geet, avsar aur boli ke hisaab se sangrah|lok geet suchi + avsar vibhajan",
  "Bachche Geet Playlist|bachchon ke Hindi geet umar aur gatividhi ke hisaab se chunna|bachche geet playlist + samay kram",
  "Workout Playlist Banana|kasrat ke tez aur dheeme hisse ke hisaab se gaano ka kram|workout playlist kram + samay suchi",
  "Padhai Focus Dhun|bina shabd wali halki dhun padhai ke mahaul ke liye chunna|focus dhun suchi + awaaz star sujhaav",
  "Shaadi Sangeet List|sangeet karyakram ke liye parivaar nritya gaano ka kram|shaadi sangeet karyakram suchi",
  "Karaoke Gaana Taiyaari|karaoke track par sur, taal aur shabd samay ka abhyaas|karaoke abhyaas kram + gaana chunav",
  "Audiobook Sunna Aadat|audiobook sunte samay gati, viram aur bindu note karne ki aadat|audiobook sunne ka saptahik kram",
  "Sound Effect Chunna|kahani video ke liye darwaza, baarish aur kadam jaisi dhvani chunna|sound effect suchi + upyog sthan",
  "Dhun Par Lyrics|taiyaar dhun ki lay par Hindi shabd baithakar geet likhna|dhun par geet ka khaaka + tukbandi suchi",
 ],
"translation-language": [
  "Dawa Label Samjho|dawa packet english nirdesh matlab|label ka saral matlab aur doctor se poochhne wale sawaal",
  "Bank SMS Samjho|bank debit credit message matlab|har bank SMS ka saral arth suchi",
  "Photo Text Anuvaad|board poster photo text padhna|photo text ka hindi arth",
  "Address English Likhna|ghar pata english format mein|saaf english address block",
  "Naam Spelling Jaanch|documents mein naam spelling milan|spelling antar report aur sudhar suchi",
  "Tarih Rakam Shabdon|cheque rakam shabdon mein likhna|rakam aur tariq english shabdon mein",
  "Doctor English Baat|doctor ko lakshan english batana|lakshan bolne ke english vakya",
  "Hotel English Baat|hotel reception english bolchaal|checkin checkout english vakya suchi",
  "Punjabi Bolchaal Basics|punjabi roz bolchaal shabd|punjabi vakya hindi arth saath",
  "Marathi Bolchaal Basics|marathi roz bolchaal shabd|marathi vakya hindi arth saath",
  "Shayari Bhaav Anuvaad|shayari bhaav rakhe anuvaad|bhaav sahit anuvaad aur note",
  "Gaana Lyrics Matlab|english gaane bolon ka matlab|line dar line hindi arth",
 ],
"security-authorized": [
  "OTP Thagi Roko|otp maangne wale fraud pehchan|otp suraksha niyam aur jawab script",
  "UPI Fraud Jaanch|upi payment request thagi jaanch|payment se pehle jaanch suchi",
  "SIM Swap Suraksha|apna mobile number sim suraksha|sim lock aur operator jaanch suchi",
  "Login History Dekho|apne account active session jaanch|ajnabi login band karne ke kadam",
  "QR Code Jaanch|qr scan se pehle link jaanch|qr suraksha jaanch suchi",
  "Public WiFi Savdhaani|cafe hotel wifi apna phone suraksha|public wifi surakshit istemal suchi",
  "Data Leak Jaanch|apna email data leak jaanch|leak mile to badlav kadam suchi",
  "Apni Website Headers|apni site security headers jaanch|headers report aur sudhar suchi",
  "Apni Site Certificate|apne domain ssl expiry jaanch|certificate sthiti aur renewal yaad suchi",
  "Duplicate Bug Jaanch|report se pehle duplicate khojna|authorized report ke liye duplicate jaanch note",
  "Lab Abhyaas Plan|authorized lab mein suraksha abhyaas|hafta bhar lab practice plan",
  "Recovery Email Jaanch|account recovery email number audit|recovery setting sudhar suchi",
 ],
"legal-admin": [
  "Vivah Praman Patra|shaadi certificate kagaz prakriya jaankari|kagaz suchi aur aavedan kadam",
  "Mrityu Praman Patra|mrityu certificate kagaz prakriya jaankari|kagaz suchi aur aavedan kadam",
  "Niwas Praman Patra|domicile niwas kagaz jaankari|niwas praman kagaz suchi",
  "E Shram Card|e shram registration kagaz jaankari|registration kagaz aur kadam suchi",
  "Ayushman Card Kagaz|ayushman yojana card jaankari|patrata jaanch aur kagaz suchi",
  "Gas Connection Transfer|lpg gas transfer kagaz jaankari|transfer kagaz aur kadam suchi",
  "Vehicle RC Transfer|gaadi naam transfer kagaz jaankari|rc transfer kagaz suchi",
  "Traffic Challan Samjho|challan status bhugtan jaankari|challan jaanch kadam suchi",
  "Udyam Registration Kagaz|msme udyam registration jaankari|udyam registration kagaz suchi",
  "FSSAI License Kagaz|khana dukaan fssai kagaz jaankari|license prakar aur kagaz suchi",
  "PF UAN Kaam|epf uan activation jaankari|uan sakriya karne ke kadam",
  "Marksheet Naam Sudhar|board marksheet sudhar kagaz jaankari|sudhar aavedan kagaz suchi",
 ],
"career-jobs": [
  "Naukri Scam Pehchan|naukri ke naam fees thagi|scam sanket jaanch suchi",
  "Referral Maangna Message|employee referral vinamr message|referral maangne ka taiyaar message",
  "HR Call Taiyaari|pehli hr screening call jawab|hr sawaal jawab abhyaas suchi",
  "Group Discussion Abhyaas|group discussion vishay tark|bolne ke mudde aur abhyaas plan",
  "Aptitude Test Taiyaari|aptitude ganit tark abhyaas|roz abhyaas vishay suchi",
  "CTC Breakup Samjho|ctc inhand katauti breakup naukri offer|ctc hisaab saral samjhai",
  "Offer Letter Samjho|offer letter shartein padhna|sharton ki jaanch suchi",
  "Joining Kagaz Checklist|naukri pehle din kagaz|joining documents taiyaar suchi",
  "Resignation Letter Likhna|notice dekar naukri chhodna patra|vinamr resignation patra draft",
  "Notice Period Baat|notice period kam karwana baat|manager se baat mudde suchi",
  "Background Verification Kagaz|bgv jaanch kagaz taiyaari|verification kagaz suchi",
  "Gap Samjhana Interview|padhai naukri gap jawab|gap samjhane ka saaf jawab",
 ],
"shopping-consumer": [
  "AC Chunna Sahi|kamra size ton star rating|budget anusar ac chunav suchi",
  "Inverter Battery Chunna|ghar load inverter hisaab|va aur battery size sifarish suchi",
  "RO Purifier Chunna|paani tds ro chunav|tds anusar purifier suchi",
  "Earbuds Chunna Sahi|earbuds battery call quality|budget earbuds tulna suchi",
  "Smartwatch Chunna Sahi|smartwatch display battery feature|feature anusar chunav suchi",
  "Creator Mic Chunna|video recording mic budget|mic prakar aur chunav suchi",
  "Mattress Chunna Sahi|gadda size sakhti neend|size aur firmness sifarish",
  "Gold Kharid Jaanch|sona hallmark making charge|gold bill jaanch suchi",
  "Purana Phone Bechna|purane phone resale daam taiyaari|data saaf aur bechne suchi",
  "Exchange Offer Jaanch|purana saaman exchange shartein|exchange mulya jaanch suchi",
  "COD Parcel Savdhaani|cash delivery parcel jaanch|parcel lete samay jaanch suchi",
  "Shaadi Kharid List|shaadi shopping budget suchi|prathmikta sahit kharid suchi",
 ],
"personal-growth": [
  "Mana Karna Seekho|bina jhagda inkaar karna seema|mana karne ke vinamr vakya",
  "Sunna Seekho Dhyaan|dusre ki baat poori sunna|sunne ka roz abhyaas plan",
  "Tulna Band Karo|dusron se tulna rokna|tulna rokne ke roz kadam",
  "Asafalta Sambhalna Seekho|fail hone par phir uthna|asafalta ke baad uthne plan",
  "Faisla Lena Seekho|mushkil faisla soch samajh|fayda nuksan tulna patra",
  "Meditation Shuruaat Roz|paanch minute dhyaan abhyaas|saat din dhyaan abhyaas plan",
  "Chhoti Jeet Ginna|roz chhoti safalta likhna|jeet suchi banane ka tareeka",
  "Khud Se Baat|nakaratmak self talk badalna|sahaj sakaratmak vakya suchi",
  "Sharirik Bhasha Sudhar|body language aatmavishwas abhyaas|roz posture abhyaas suchi",
  "Dhairya Abhyaas Roz|queue traffic mein dhairya|dhairya badhane ke chhote abhyaas",
  "Madad Maangna Seekho|bina jhijhak madad maangna|madad maangne ke saaf vakya",
  "Dosti Nibhana Routine|doston ka haal poochna|hafta dosti sampark plan",
 ],
"tech-devices": [
  "OTP SMS Gayab|otp message nahi aana|otp na aane ke jaanch kadam",
  "SIM Network Problem|mobile signal network gayab|network sudhar jaanch suchi",
  "Mobile Data Khatm|data jaldi khatm hona|data khapat jaanch report",
  "Hotspot Chalana Seekho|phone hotspot laptop jodna|hotspot setting kadam suchi",
  "Charging Problem Fix|phone charge nahi hona|cable port charger jaanch suchi",
  "Phone Garam Hona|phone heating karan upay|garam hone ke karan jaanch suchi",
  "Play Store Error|app download pending error|download error sudhar kadam",
  "WhatsApp Backup Restore|whatsapp chat backup wapas|restore kadam aur savdhaani suchi",
  "Voice Typing Hindi|bolkar hindi likhna setting|hindi voice typing setup kadam",
  "Lamba Screenshot Lena|scrolling screenshot lena tareeka|lamba screenshot kadam suchi",
  "File Zip Banana|phone par zip banana kholna|zip banane kholne ke kadam",
  "Esim Lagana Samjho|esim activation qr setting|esim lagane ke kadam suchi",
 ],
"ai-agent-ops": [
  "Kaam Saunpna Agent|agent ko saaf task brief|taiyaar task brief format",
  "Source Maangna Agent|agent daave saboot jaanch|srot jaanch sawaal suchi",
  "Token Kharcha Bachat|agent token kharcha kam|kharcha bachat upay suchi",
  "Model Chunna Kaam|kaam anusar ai model chunav|model chunav nirnay suchi",
  "Permission Seema Agent|agent ijazat seema tay|permission seema suchi draft",
  "Agent Log Padhna|agent kaam record jaanch|log se galti khojne suchi",
  "Subagent Kaam Baantna|parallel subagent kaam vibhajan|subagent kaam baant suchi",
  "Agent Test Banana|agent skill test case|test case aur pass suchi",
  "Prompt Library Banana|roz prompt save reuse|prompt sangrah vyavastha suchi",
  "Sawaal Pehle Agent|jawab se pehle spasht sawaal|clarification sawaal format",
  "Rukna Kab Agent|agent ruk kar poochhne shartein|stop condition suchi draft",
  "Lamba Kaam Checkpoint|lambe agent kaam status checkpoint|checkpoint report format",
 ],
}
for _cat, _new in NEW_SKILLS.items():
    _steps, _safety, _items = DATA[_cat]
    DATA[_cat] = (_steps, _safety, _items + _new)

# --- v0.10 skills upgrade -------------------------------------------------
# Har category ke liye: (input sawaal, template lines, quality checklist,
# aam galtiyan). Generator inhe har skill ke apne focus/deliverable se
# jodta hai, isliye 500 skills gehri bhi hain aur regenerable bhi.
EXTRA = {
"hindi-writing": (["Kahani ka mood aur audience kya hai?","Kitni lambai chahiye (shabd/episode)?","Pichhla hissa ya kirdaar pehle se tay hai kya?"],
 ["Hook: [pehli line mein sawaal/raaz]","Scene: [jagah + kirdaar + takraav]","Mod: [nayi jaankari jo sab badal de]","Ant: [adhoora sawaal — agla hissa sunna pade]"],
 ["Pehli 3 line mein sawaal khada hua?","Har scene mein kuch naya hua, sirf baatein nahi?","Dialogue bolne par natural lagta hai?","Ant par rukna mushkil hai (cliffhanger/payoff)?"],
 ["Shuruaat mein lamba parichay dekar bore karna","Har kirdaar ka ek jaisa bolna","Twist bina setup ke achanak laana","Ek hi baat dohra kar lambai badhana"]),
"youtube-video": (["Video kis ke liye hai aur kitna lamba?","Topic par pehle se kuch bana hai kya?","Face dikhana hai ya faceless?"],
 ["0:00 Hook: [2 second mein vaada/sawaal]","0:30 Setup: [masla saaf shabdon mein]","Beech: [har 20-30 sec mein naya mod/visual]","Ant: [payoff + agle video ka ishara]"],
 ["Pehle 2 second mein rukne ki wajah hai?","Title aur thumbnail ek hi vaada karte hain?","Captions bade, saaf, Roman Hindi mein hain?","AI disclosure aur copyright check hua?"],
 ["Lamba intro/logo animation se shuru karna","Title mein jhootha clickbait jo video mein nahi","Ek hi visual par minute bhar rukna","Publish se pehle audio/caption na jaanchna"]),
"instagram-social": (["Account kis cheez ka hai (dukaan/creator)?","Audience kaun hai, kis sheher/bhasha ki?","Maqsad kya hai — order, follower, ya jaankari?"],
 ["Pehla frame: [bada text hook]","Beech: [ek idea, 3 chhote point]","Ant: [sawaal jiska jawab comment mein aaye]","Caption: [hook line + fayda + link/CTA]"],
 ["Pehla frame bina awaaz ke bhi samajh aata hai?","Ek reel mein sirf ek idea hai?","Caption mein sawaal ya CTA hai?","Hashtag kam aur relevant hain?"],
 ["Har reel mein sab kuch ek saath bechna","Fake follower/like kharidna","Dusro ki reel bina ijazat uthana","Post karke comments ka jawab na dena"]),
"freelance-business": (["Kaunsi service bechni hai aur kis platform par?","Pehle kaam ka koi namoona hai kya?","Kitna samay roz de sakte ho?"],
 ["Title: [service + kis ke liye + natija]","Package: Basic/Standard/Premium — farq saaf","Sample: [chhota namoona pehle]","Delivery: [samay + revision ki hadd likhit mein]"],
 ["Daam kaam ke hisaab se hai, andaze se nahi?","Sample asli kaam dikhata hai?","Revision ki hadd pehle se likhi hai?","Payment platform ke andar hi rahega?"],
 ["Bahut kam daam rakhkar khud ko thakana","Bina sample ke bade vaade karna","Platform ke bahar payment par raazi hona","Har baat munh-zabaani rakhna, likhit nahi"]),
"bolosite-shop-marketing": (["Dukaan kis cheez ki hai aur kahan hai?","Dukaandaar ki sabse badi pareshaani kya hai?","WhatsApp number aur rate list ready hai kya?"],
 ["Pitch: 'Bhaiya, 2 minute mein aapki dukaan online — bolne se website banegi'","Demo: [unki dukaan ka naam bolkar site banao]","Fayda: [WhatsApp order + QR counter par]","Bandobast: [link unke WhatsApp status par lagao]"],
 ["Demo unki apni dukaan par dikhaya?","Har daava bolosite.in se mel khata hai?","Example ko example hi bola, jhootha customer nahi?","QR aur WhatsApp order samjhaya?"],
 ["Tech shabd jhaad kar dukaandaar ko darana","Jhoothe customer/testimonial ginana","Pehle Pro bechna, free fayda baad mein","Visit ka record na rakhna"]),
"coding": (["Kya banana hai, ek line mein?","Kaunsi bhasha/tool chal raha hai?","Error aa raha hai to poora message kya hai?"],
 ["Problem: [input -> output saaf likho]","Chhota version: [sabse chhota chalta hua hissa]","Test: [2-3 example par jaancho]","README: [chalane ke steps]"],
 ["Code chalakar test kiya, sirf likha nahi?","Error aane par saaf message aata hai?","Password/key code mein to nahi?","Ek baar mein ek badlav test kiya?"],
 ["Poora bada program ek saath likhne ki koshish","Error message padhe bina andaza lagana","Dusre ka code bina license copy karna","Backup/commit bina bada badlav karna"]),
"web-research": (["Asal sawaal kya hai, ek line mein?","Kitni taaza jaankari chahiye?","Faisla kis cheez par lena hai?"],
 ["Sawaal: [saaf shabdon mein]","Source 1/2/3: [naam + tareekh + link]","Tathya: [jo pakka hai] | Raay: [jo andaza hai]","Natija: [faisle ke liye saar]"],
 ["Kam se kam 2-3 source mile?","Tareekh dekhi, purani khabar to nahi?","Tathya aur raay alag rakhe?","Har bade daave ke saath source hai?"],
 ["Ek hi video/post par bharosa karna","Afwaah ko tathya ki tarah likhna","Purani keemat/niyam ko naya batana","Source link diye bina daava karna"]),
"productivity": (["Aaj ke 3 sabse zaroori kaam kaun se hain?","Kitna samay asal mein milega?","Sabse badi rukawat kya hai?"],
 ["Subah: [3 zaroori kaam, pehla sabse mushkil]","Focus block: [25 min kaam, 5 min aaram]","Shaam: [tick karo jo hua, kal ki list]","Hafta: [ek din halka rakho]"],
 ["List mein 3 se zyada 'zaroori' to nahi?","Bada kaam chhote hisso mein tota hai?","Phone door rakhne ka bandobast hai?","Neend/aaram plan mein hai?"],
 ["20 kaam ki list banakar kuch na karna","Har kaam ek saath shuru karna","Thakaan mein bhi zabardasti karna","Kal ki list raat ko na banana"]),
"money-finance": (["Mahine ki aamdani lagbhag kitni hai?","Sabse bada kharch kahan hota hai?","Koi karz/EMI chal raha hai kya?"],
 ["Aamdani: [kul] | Zaroorat: [kiraya/rashan/bill]","Bachat pehle: [chhoti rakam alag]","Shauk: [bacha hua hi]","Mahina ant: [hisaab milao]"],
 ["Aamdani-kharch likha hua hai, andaza nahi?","Bachat kharch se pehle alag hui?","Koi scheme bina jaanche to nahi li?","Emergency ke liye kuch bacha hai?"],
 ["Dikhave ke liye karz lena","'Double paisa' wali scheme mein phasna","Kharch likhna band kar dena","OTP kisi ko batana"]),
"learning-study": (["Kya seekhna hai aur kis liye (exam/kaam)?","Roz kitna samay mil sakta hai?","Abhi kis star par ho?"],
 ["Naksha: [poora syllabus/vishay ek page par]","Roz: [thoda padho + bina dekhe yaad karo]","Galti list: [jo bhoolte ho wahi dohrao]","Hafta test: [khud ko jaancho]"],
 ["Padhne ke baad bina dekhe suna sakte ho?","Galtiyon ki list ban rahi hai?","Roz thoda ho raha hai, ek din mein sab nahi?","Seekha hua kisi ko samjhaya?"],
 ["Sirf video dekhna, abhyaas na karna","Ratna bina samjhe","Exam se ek raat pehle sab karna","Nakal ki taiyaari karna"]),
"health-habits": (["Sabse badi pareshaani kya hai (neend/thakaan/wazan)?","Din bhar ka routine kaisa hai?","Koi bimari/dawa chal rahi hai kya?"],
 ["Chhoti aadat: [ek hi badlav, 7 din]","Record: [roz tick karo]","Neend/paani/chalana: [pehle ye teen]","Hafta baad: [badlav dekho, phir agla kadam]"],
 ["Badlav itna chhota hai ki roz ho sake?","Record rakha ja raha hai?","Dard/bimari mein doctor ko dikhaya?","Dawa apne mann se to nahi badli?"],
 ["Ek saath sab aadat badalne ki koshish","YouTube dekh kar dawa lena","Dard ko lambe samay tak taalna","Crash diet se kamzori laana"]),
"travel": (["Kahan jana hai aur kab?","Budget kul kitna hai?","Saath mein kaun-kaun hai?"],
 ["Aana-jaana: [train/bus + samay]","Rukna: [jagah + keemat + check-in]","Din plan: [roz 2-3 jagah, ek din halka]","Wapsi: [pehle se tay]"],
 ["Ticket/hotel ki keemat booking se pehle jaanchi?","Dastavej ki photo phone mein hai?","Ek din aaram ke liye khaali hai?","Emergency number/naqdi saath hai?"],
 ["Har din mein 6 jagah bhar dena","Anjaan link par ticket payment karna","Wapsi ka plan na banana","Saara paisa ek hi jagah rakhna"]),
"home-family": (["Ghar mein kitne log hain?","Sabse zyada pareshaani kis kaam mein hai?","Mahine ka ghar-budget kitna hai?"],
 ["List: [kaam + din + zimmedaar]","Rashan: [khatm hone se pehle list]","Hafta: [ek din bada saaf-safai]","Mahina: [bill/budget review]"],
 ["Kaam likhe hue hain, yaad par nahi?","Zimmedaari baanti hui hai?","Bill ki tareekh yaad rakhne ka bandobast hai?","Bijli/gas ka kaam mistri ko diya?"],
 ["Sab kaam ek hi insaan par daalna","Rashan khatm hone par bhaagna","Bill ki aakhri tareekh bhoolna","Chhote kaam taal-taal kar pahad banana"]),
"communication": (["Kise aur kya kehna hai?","Rishta kaisa hai (dost/afsar/graahak)?","Natija kya chahiye is baat se?"],
 ["Shuruaat: [salaam + maksad ek line mein]","Baat: [tathya, ilzaam nahi]","Maang: [saaf agla kadam]","Ant: [dhanyavaad + samay]"],
 ["Baat chhoti aur saaf hai?","Gusse mein to nahi bheja ja raha?","Agla kadam saaf likha hai?","Niji jaankari to nahi ja rahi?"],
 ["Lambe ghuma-phira kar asal baat chhupana","Gusse mein message bhej dena","Sabke saamne kisi ko neecha dikhana","Zaroori baat likhit mein na rakhna"]),
"data-spreadsheets": (["Data kis cheez ka hai aur kitna bada?","Report kis ko dikhani hai?","Galti kahan sabse zyada hoti hai?"],
 ["Column: [naam saaf, ek row = ek record]","Formula: [total/average, jaanch ke saath]","Chart: [ek nazar mein saar]","Backup: [copy alag jagah]"],
 ["Total haath ke hisaab se milta hai?","Duplicate entry jaanchi?","Sheet kis-kis ko dikh rahi hai pata hai?","Backup copy hai?"],
 ["Ek cell mein sab kuch bhar dena","Formula bina jaanche aage badhana","Niji data sabke saath share karna","Original file par hi prayog karna"]),
"design-creative": (["Design kahan lagega (poster/thumbnail/card)?","Dekhne wala kaun hai, kitni door se dekhega?","Kya shabd zaroor aane chahiye?"],
 ["Bada text: [3-4 shabd, pehle padha jaye]","Rang: [2-3 rang, tez farq]","Tasveer: [ek hi dhyaan kheenchne wali]","Khaali jagah: [bheed nahi]"],
 ["Chhote size mein bhi padha jata hai?","Rang 3 se zyada to nahi?","Dusre ka design copy to nahi?","Font/photo ka license dekha?"],
 ["Har khaali jagah bhar dena","Halke rang par halka text","10 font ek saath use karna","Print se pehle size na jaanchna"]),
"audio-music": (["Record kahan aur kis se karoge?","Awaaz kis kaam ke liye hai (kahani/video)?","Background mein shor kitna hai?"],
 ["Jagah: [shant kamra, pankha band]","Doori: [phone munh se ek haath door]","Take: [chhote hisso mein record]","Sunna: [headphone se galti pakdo]"],
 ["Awaaz saaf hai, goonj to nahi?","Music awaaz se halka hai?","Copyrighted gaana to nahi use hua?","File ka naam aur backup hai?"],
 ["Shor wali jagah record karna","Phone munh se chipka lena","Poora lamba take ek saans mein","Bina sune publish kar dena"]),
"translation-language": (["Kis bhasha se kis bhasha mein badalna hai?","Padhne wala kaun hai?","Naam/number/tareekh khaas hain kya?"],
 ["Pehle poora matlab samjho","Bhaav badlo, shabd-dar-shabd nahi","Naam/number dobara milao","Zor se padhkar natural jaancho"],
 ["Matlab wahi hai jo asal mein tha?","Naam, number, tareekh sahi hain?","Padhne par natural lagta hai?","Kanooni/medical hai to expert jaanch hui?"],
 ["Shabd-dar-shabd anuvaad se matlab bigaadna","Muhavare ko seedha badal dena","Number galat likh dena","Bina padhe bhej dena"]),
"security-authorized": (["Test apne account/site par hai ya likhit ijazat wala program?","Scope mein kya-kya allowed hai?","Saboot kaise rakhoge (screenshot/steps)?"],
 ["Scope padho: [allowed / not allowed alag likho]","Apna test account banao, asli user data kabhi nahi","Ek jaanch, ek record — tareekh ke saath","Report: [kadam + saboot + asar saaf shabdon mein]"],
 ["Har test scope ke andar hai?","Asli user ka data chhua to nahi?","Saboot dohraaya ja sakta hai?","Report mein asar saaf samjhaya?"],
 ["Bina ijazat dusre ke system mein ghusna","Asli user ka data nikaalna/dikhana","Scope se bahar jaanch karna","Bug mile to dhamki dekar paisa maangna"]),
"legal-admin": (["Kaam kis daftar/yojana ka hai?","Kaun se kagaz pehle se hain?","Aakhri tareekh kya hai?"],
 ["Kagaz list: [asal + photo + copy]","Form: [nirdesh padhkar bharo]","Jama: [raseed/number lo]","Record: [tareekh aur sthiti note karo]"],
 ["Asal kagaz ki copy surakshit hai?","Naam/tareekh har jagah ek jaisi hai?","Raseed mili aur sambhali?","Dalal ko paisa to nahi diya?"],
 ["Jhootha kagaz banana","Bina raseed paisa dena","Aakhri tareekh par bhaagna","OTP kisi ko batana"]),
"career-jobs": (["Kaunsi naukri/kaam chahiye?","Abhi kaunsi skill pakki hai?","Sheher ya ghar baithe kaam?"],
 ["Resume: [skill + kaam + natija, ek page]","Har job ke liye thoda badlav","Interview: [company jaano, sawaal abhyaas]","Record: [kahan apply kiya, kab]"],
 ["Resume mein sach hai, badha-chadha nahi?","Har application ka record hai?","Naukri ke naam par paisa to nahi manga gaya?","Interview se pehle company jaani?"],
 ["Ek hi resume har jagah bhejna","Jhootha anubhav likhna","Naukri ke liye pehle paisa dena","Apply karke bhool jana, follow-up nahi"]),
"shopping-consumer": (["Kya kharidna hai aur budget kitna?","Kis kaam ke liye chahiye?","Purana wala kyun badalna hai?"],
 ["Zaroorat list: [jo chahiye hi chahiye]","2-3 jagah daam milao","Return/warranty niyam padho","Bill sambhal kar rakho"],
 ["Daam 2-3 jagah milaya?","Review ki tareekh/photo dekhi?","Return niyam saaf hai?","Anjaan link par payment to nahi?"],
 ["Sale dekh kar bina zaroorat kharidna","Bahut saste ke chakkar mein dhokha khana","Bill phenk dena","EMI ka kul kharch na ginna"]),
"personal-growth": (["Kaunsi ek aadat badalni hai?","Roz kitna samay de sakte ho?","Pehle kya rukawat aayi thi?"],
 ["Ek chhota badlav: [itna chhota ki roz ho]","Record: [roz tick]","Sangat: [achhe log/content]","Mahina review: [kya badla, agla kadam]"],
 ["Badlav roz ho sakta hai, bojh to nahi?","Record chal raha hai?","Khud ko dusro se tolna band hai?","Man bhaari ho to baat ki kisi se?"],
 ["Ek saath 10 aadat badalna","Ek din chootne par sab chhod dena","Dusro se tulna karke himmat todna","Sirf sochna, chhota kadam na uthana"]),
"tech-devices": (["Device kaunsi hai aur masla kya hai?","Masla kab se hai, kuch badla tha kya?","Backup hai kya photo/data ka?"],
 ["Pehle restart karke dekho","Setting badlo to pehle note karo","Backup: [photo/data surakshit]","Update: [samay par karo]"],
 ["Backup liya badlav se pehle?","Anjaan app/link to nahi khola?","OTP/password kisi ko to nahi diya?","Masla theek hua, jaanch liya?"],
 ["OTP bank/company ke naam par dena","Anjaan APK install karna","Bina backup factory reset karna","Har setting ek saath badal dena"]),
"ai-agent-ops": (["Agent se kya kaam karwana hai?","Natija kaisa dikhna chahiye?","Kaunsi jaankari agent ko nahi deni?"],
 ["Brief: [kaam + maksad + hadd saaf likho]","Chhota test pehle, phir bada kaam","Natija khud jaancho","Achha prompt save kar lo"],
 ["Brief mein maksad aur hadd saaf hai?","Natija jaancha, andha bharosa nahi?","Password/OTP agent ko to nahi diya?","Paisa/publish wala kadam khud jaancha?"],
 ["Agent ko password/OTP dena","Bina jaanche natija aage bhej dena","Ek saath bahut bada kaam dena","Galti par niyam na sudharna"]),
}

# --- v0.11 skills round 2 -------------------------------------------------
# EXAMPLE: har category ke liye worked-example ka dhancha. {title}/{focus}/
# {deliverable} skill ke apne shabdon se bharte hain. Ye sirf namuna hai —
# asal jawab user ki asal jaankari se bane, namune ko copy na karo.
EXAMPLE = {
"hindi-writing": ["User: \"Meri suspense kahani ke liye {focus} chahiye, audience phone par sunne wale hain.\"",
 "Jawab ka namuna: pehle 1 line mein mood pakdo, phir {deliverable} do — har option ke saath ek line mein kyun kaam karega. Aakhir mein bolo: \"Inmein se jo pasand aaye, usi par agla scene banata hoon.\""],
"youtube-video": ["User: \"Mere video ke liye {focus} batao, channel naya hai.\"",
 "Jawab ka namuna: {deliverable} number karke do, sabse majboot pehle. Har ek ke saath chhoti wajah (kyun rukega darshak). Ant mein ek sawaal: \"Kaunsa wala final karun, usi hisaab se aage badhta hoon?\""],
"instagram-social": ["User: \"Meri dukaan ki reel ke liye {focus} chahiye.\"",
 "Jawab ka namuna: {deliverable} ready-to-post roop mein do — copy-paste karne layak. Saath mein ek line: kab post karna aur pehle ghante kya karna hai. Jhootha daava bilkul nahi."],
"freelance-business": ["User: \"Freelance mein {focus} kaise karun, pehla client chahiye.\"",
 "Jawab ka namuna: {deliverable} seedha istemal layak do, phir 3 chhote kadam aaj ke liye. Daam/samay likhit mein rakho aur scam wali chetaavni ek line mein do."],
"bolosite-shop-marketing": ["User: \"Ek kirana dukaan wale ko {focus} samjhana hai.\"",
 "Jawab ka namuna: {deliverable} dukaandaar ki bhasha mein do — pehle free fayda (bolne se website, WhatsApp order), Pro baad mein. Example ko example hi bolo, jhootha customer kabhi mat ginnao."],
"coding": ["User: \"Mujhe {focus} hai, Python seekh raha hoon.\"",
 "Jawab ka namuna: pehle chhota chalta hua {deliverable} do, phir har hisse ko 1-1 line mein samjhao, ant mein chalane ka command aur ek test example. Password/key code mein kabhi nahi."],
"web-research": ["User: \"{focus} par sahi jaankari chahiye, faisla lena hai.\"",
 "Jawab ka namuna: {deliverable} mein tathya aur raay alag rakho, har bade daave ke saath source + tareekh. Jo pakka nahi, use saaf \"andaza\" bolo."],
"productivity": ["User: \"Din bhar busy rehta hoon, {focus} kaise karun?\"",
 "Jawab ka namuna: {deliverable} aaj se shuru hone layak do — 3 se zyada 'zaroori' nahi. Har kadam ke saath samay likho aur raat ke review ka ek sawaal do."],
"money-finance": ["User: \"Paise ko lekar {focus} samajhna hai, aamdani kam hai.\"",
 "Jawab ka namuna: {deliverable} asal numberon ke namune ke saath do (namuna hai, saaf bolo), bachat pehle alag. Ant mein: ye jaankari hai, financial salah nahi; bada faisla expert se."],
"learning-study": ["User: \"Padhai mein {focus} mushkil lagta hai, roz 1 ghanta milta hai.\"",
 "Jawab ka namuna: {deliverable} roz ke chhote hisso mein do, har hisse ke baad bina dekhe yaad karne ka test. Galti list banane ko bolo — wahi asal sudhar hai."],
"health-habits": ["User: \"Sehat ke liye {focus} shuru karna hai.\"",
 "Jawab ka namuna: {deliverable} ek chhoti aadat se shuru karo jo roz ho sake, 7 din ka record rakho. Dard/bimari/dawa ki baat aaye to saaf bolo: doctor ko dikhao, ye salah nahi hai."],
"travel": ["User: \"Yatra ke liye {focus} chahiye, budget kam hai.\"",
 "Jawab ka namuna: {deliverable} din ke hisaab se do, kharch alag-alag (aana-jaana/rukna/khana), ek din halka rakho. Keemat booking se pehle khud jaanchne ko bolo."],
"home-family": ["User: \"Ghar mein {focus} ka bandobast karna hai.\"",
 "Jawab ka namuna: {deliverable} zimmedaari baant kar do (kaun, kab), list aisi ki fridge par lag sake. Bijli/gas ka bada kaam mistri ko — ye ek line zaroor."],
"communication": ["User: \"Mujhe {focus} hai, baat bigadne ka darr hai.\"",
 "Jawab ka namuna: {deliverable} ready-to-send roop mein do — chhota, saaf, ilzaam bina. Saath mein bolo kab bhejna hai aur gusse mein bilkul nahi."],
"data-spreadsheets": ["User: \"Sheet mein {focus} karna hai, data thoda bikhra hai.\"",
 "Jawab ka namuna: {deliverable} column ke naam aur ek bhari hui namuna row ke saath do, formula likh kar dikhao aur total haath se milane ko bolo. Niji data share karne se pehle chetaavni."],
"design-creative": ["User: \"Mere liye {focus} banana hai, dukaan par lagega.\"",
 "Jawab ka namuna: {deliverable} bada text pehle, 2-3 rang, khaali jagah ke saath varnan karo. Chhote size mein padha jayega ya nahi — ye jaanch bhi batao. Dusre ka design copy nahi."],
"audio-music": ["User: \"Awaaz ko lekar {focus} karna hai, phone se record karta hoon.\"",
 "Jawab ka namuna: {deliverable} kadam-dar-kadam do — jagah, doori, take, phir headphone se sunna. Copyrighted gaana bina ijazat nahi, ye saaf bolo."],
"translation-language": ["User: \"{focus} karke do, padhne wala aam aadmi hai.\"",
 "Jawab ka namuna: {deliverable} bhaav badal kar do, naam/number/tareekh dobara milao. Mushkil shabd ke neeche chhota matlab bhi do taaki seekh bhi ho."],
"security-authorized": ["User: \"Apne account par {focus} jaanchna hai, ijazat hai.\"",
 "Jawab ka namuna: {deliverable} sirf apne/authorized scope mein kadam-dar-kadam do, saboot kaise rakhna hai batao. Asli user ka data chhuna mana hai — ye pehle bolo."],
"legal-admin": ["User: \"Kagaz ke kaam mein {focus} hai, kahan se shuru karun?\"",
 "Jawab ka namuna: {deliverable} kagaz list + kadam + raseed ke saath do. Saaf bolo ye kanooni salah nahi hai, bade mamle mein vakil/daftar se poochho."],
"career-jobs": ["User: \"Naukri ke liye {focus} chahiye, tajurba kam hai.\"",
 "Jawab ka namuna: {deliverable} sach par rakho, har point ke saath asal kaam ka namuna. Ant mein aaj ka ek kadam (apply/follow-up) aur naukri ke naam par paisa dene se chetaavni."],
"shopping-consumer": ["User: \"Kharidne se pehle {focus} samajhna hai, budget tay hai.\"",
 "Jawab ka namuna: {deliverable} zaroorat ke hisaab se do, 2-3 jagah daam milane aur return niyam padhne ko bolo. Bahut sasta = dhokha ho sakta hai, ye yaad dilao."],
"personal-growth": ["User: \"Khud ko badalne ke liye {focus} shuru karna hai.\"",
 "Jawab ka namuna: {deliverable} itna chhota rakho ki roz ho sake, record ka tareeka do. Ek din choote to sab khatm nahi — ye himmat wali baat ant mein zaroor."],
"tech-devices": ["User: \"Device mein {focus} ki pareshaani hai.\"",
 "Jawab ka namuna: {deliverable} sabse aasan jaanch se shuru karo (restart/backup), har kadam ke baad 'hua kya?' OTP/password kisi ko nahi — ye chetaavni har baar."],
"ai-agent-ops": ["User: \"Agent se {focus} karwana hai, natija sahi chahiye.\"",
 "Jawab ka namuna: {deliverable} saaf brief ke roop mein do — kaam, maksad, hadd. Chhota test pehle, natija khud jaancho. Password/OTP agent ko kabhi nahi."],
}

# --- v1.1 skills round 3 -------------------------------------------------
# Devanagari triggers: Roman shabd -> Hindi lipi, taaki "कहानी का हुक"
# jaisi Devanagari query bhi sahi skill se match ho. Category ke khaas
# Devanagari shabd ROUND3[cat]["dev"] mein hain.
DEV_WORD = {
 "kahani":"कहानी","kahaani":"कहानी","hook":"हुक","suspense":"सस्पेंस",
 "dialogue":"संवाद","kirdaar":"किरदार","character":"किरदार","villain":"खलनायक",
 "khalnayak":"खलनायक","twist":"ट्विस्ट","scene":"सीन","episode":"एपिसोड",
 "video":"वीडियो","thumbnail":"थंबनेल","title":"शीर्षक","caption":"कैप्शन",
 "reel":"रील","dukaan":"दुकान","dukan":"दुकान","pitch":"पिच","budget":"बजट",
 "paisa":"पैसा","paise":"पैसे","bachat":"बचत","kharch":"खर्च","kharcha":"खर्चा",
 "naukri":"नौकरी","resume":"रिज़्यूमे","interview":"इंटरव्यू","padhai":"पढ़ाई",
 "sehat":"सेहत","neend":"नींद","safar":"सफ़र","yatra":"यात्रा","ghar":"घर",
 "parivaar":"परिवार","photo":"फोटो","tasveer":"तस्वीर","awaaz":"आवाज़",
 "awaz":"आवाज़","gaana":"गाना","anuvaad":"अनुवाद","bhasha":"भाषा",
 "suraksha":"सुरक्षा","password":"पासवर्ड","kagaz":"कागज़","form":"फॉर्म",
 "khana":"खाना","samay":"समय","kaam":"काम","likhna":"लिखना","seekho":"सीखो",
 "banana":"बनाना","samjho":"समझो","jaanch":"जाँच","report":"रिपोर्ट",
 "list":"सूची","plan":"योजना","shuruaat":"शुरुआत","sudhar":"सुधार",
 "galti":"गलती","graahak":"ग्राहक","bikri":"बिक्री","sales":"बिक्री",
 "customer":"ग्राहक","shop":"दुकान","story":"कहानी","money":"पैसा",
 "saving":"बचत","expense":"खर्च","income":"कमाई","kamai":"कमाई","job":"नौकरी",
 "health":"सेहत","travel":"यात्रा","image":"तस्वीर","voice":"आवाज़",
 "song":"गाना","study":"पढ़ाई","language":"भाषा","translation":"अनुवाद",
 "home":"घर","family":"परिवार","dost":"दोस्त","friend":"दोस्त","time":"समय",
 "question":"सवाल","sawaal":"सवाल","answer":"जवाब","jawaab":"जवाब",
 "help":"मदद","madad":"मदद","writing":"लिखना","food":"खाना","price":"कीमत",
 "keemat":"कीमत","daam":"दाम","free":"मुफ़्त","muft":"मुफ़्त","hindi":"हिंदी",
 "english":"अंग्रेज़ी","script":"स्क्रिप्ट","channel":"चैनल","views":"व्यूज़",
 "instagram":"इंस्टाग्राम","follower":"फॉलोअर","gig":"गिग","client":"क्लाइंट",
 "proposal":"प्रस्ताव","freelance":"फ्रीलांस","order":"ऑर्डर",
 "delivery":"डिलीवरी","review":"रिव्यू","whatsapp":"व्हाट्सएप","offer":"ऑफ़र",
 "poster":"पोस्टर","menu":"मेनू","rate":"रेट","code":"कोड","python":"पाइथन",
 "bug":"बग","error":"एरर","website":"वेबसाइट","app":"ऐप","phone":"फ़ोन",
 "mobile":"मोबाइल","computer":"कंप्यूटर","data":"डेटा","excel":"एक्सेल",
 "sheet":"शीट","chart":"चार्ट","design":"डिज़ाइन","logo":"लोगो","rang":"रंग",
 "font":"फ़ॉन्ट","audio":"ऑडियो","music":"संगीत","podcast":"पॉडकास्ट",
 "recording":"रिकॉर्डिंग","shabd":"शब्द","exam":"परीक्षा","pariksha":"परीक्षा",
 "school":"स्कूल","doctor":"डॉक्टर","dawa":"दवा","exercise":"व्यायाम",
 "train":"ट्रेन","hotel":"होटल","ticket":"टिकट","packing":"पैकिंग",
 "safai":"सफ़ाई","rashan":"राशन","bijli":"बिजली","paani":"पानी",
 "kitchen":"रसोई","email":"ईमेल","message":"संदेश","sandesh":"संदेश",
 "patra":"पत्र","speech":"भाषण","bhashan":"भाषण","birthday":"जन्मदिन",
 "janmdin":"जन्मदिन","bank":"बैंक","account":"खाता","khata":"खाता",
 "tax":"टैक्स","invoice":"बिल","bill":"बिल","loan":"कर्ज़","karz":"कर्ज़",
 "emi":"किस्त","aadhaar":"आधार","license":"लाइसेंस","passport":"पासपोर्ट",
 "praman":"प्रमाण","career":"करियर","salary":"वेतन","vetan":"वेतन",
 "internship":"इंटर्नशिप","portfolio":"पोर्टफोलियो","shopping":"खरीदारी",
 "kharidna":"खरीदना","gift":"तोहफ़ा","tohfa":"तोहफ़ा","aadat":"आदत",
 "diary":"डायरी","lakshya":"लक्ष्य","goal":"लक्ष्य","wifi":"वाईफ़ाई",
 "battery":"बैटरी","storage":"स्टोरेज","backup":"बैकअप","prompt":"प्रॉम्प्ट",
 "agent":"एजेंट","skill":"स्किल","memory":"याद","yaad":"याद",
 "reminder":"रिमाइंडर","journal":"डायरी","hisaab":"हिसाब","hisab":"हिसाब",
 "cliffhanger":"क्लिफ़हैंगर","youtube":"यूट्यूब","shorts":"शॉर्ट्स",
 "hashtag":"हैशटैग","bio":"बायो","story":"कहानी","poll":"पोल",
 "mithai":"मिठाई","kirana":"किराना","salon":"सैलून","dhaba":"ढाबा",
 "boutique":"बुटीक","clinic":"क्लीनिक","qr":"क्यूआर","pro":"प्रो",
 "partner":"पार्टनर","google":"गूगल","festival":"त्योहार","tyohar":"त्योहार",
 "referral":"रेफ़रल","followup":"फ़ॉलोअप","calendar":"कैलेंडर",
 "habit":"आदत","focus":"ध्यान","dhyaan":"ध्यान","note":"नोट",
 "notes":"नोट्स","meeting":"मीटिंग","inbox":"इनबॉक्स","weekly":"साप्ताहिक",
 "hafta":"हफ़्ता","subah":"सुबह","raat":"रात","din":"दिन","mahina":"महीना",
 "monthly":"मासिक","daily":"रोज़","roz":"रोज़","saal":"साल","year":"साल",
 "bachche":"बच्चे","bachcha":"बच्चा","buzurgo":"बुज़ुर्ग","buzurg":"बुज़ुर्ग",
 "mehmaan":"मेहमान","pet":"पालतू","paudhe":"पौधे","barsaat":"बरसात",
 "garmi":"गर्मी","thand":"ठंड","mausam":"मौसम","paani":"पानी",
 "kharcha":"खर्चा","budget":"बजट","saving":"बचत","udhaar":"उधार",
 "beema":"बीमा","insurance":"बीमा","sip":"एसआईपी","share":"शेयर",
 "bazaar":"बाज़ार","market":"बाज़ार","dukaan":"दुकान","graahak":"ग्राहक",
}

DEV_PHRASE = {
 "english se hindi": "अंग्रेज़ी से हिंदी",
 "hindi se english": "हिंदी से अंग्रेज़ी",
 "devanagari roman": "देवनागरी रोमन",
 "roman devanagari": "रोमन देवनागरी",
}

# Har category: dev (Devanagari khaas shabd), do/dont (ek khaas jodi),
# follow (ek follow-up sawaal), voice (bolkar jawab ki hidayat),
# tip (expert tip). {focus}/{deliverable}/{title} skill ke apne shabdon
# se bharte hain — isliye har skill ki hidayat usi kaam se judi hai.
ROUND3 = {
"hindi-writing": {"dev":["कहानी","किरदार","संवाद","रहस्य"],
 "do":"{focus} ko zor se padhkar sunao — jo line bolne par atke, use chhota karo",
 "dont":"Har kirdaar ko ek jaisi bhasha mat bulwao; {deliverable} mein har awaaz alag rakho",
 "follow":"Kya isi {focus} par agla scene bhi banaun, ya pehle kirdaar pakka karein?",
 "voice":"Voice mode mein pehle sabse majboot option sunao, phir ek line mein wajah — poori list ek saans mein mat padho.",
 "tip":"Hook ka asli test: pehli line sunne ke baad 'phir kya hua?' poochhne ka mann kare to hook kaam kar raha hai."},
"youtube-video": {"dev":["वीडियो","थंबनेल","शीर्षक","चैनल"],
 "do":"{focus} ko phone par chhote size mein jaancho — wahi asal darshak hai",
 "dont":"Title/thumbnail mein woh vaada mat karo jo video mein hai hi nahi",
 "follow":"Kya {deliverable} ke saath thumbnail text bhi banaun taaki jodi pakki ho jaye?",
 "voice":"Voice mode mein sirf pehla hook aur ek wajah bolo, baaki options chat mein likhe rahenge.",
 "tip":"Retention ka raaz: har 20-30 second mein ek naya sawaal khada karo, jawab thoda rok kar do."},
"instagram-social": {"dev":["रील","कैप्शन","फॉलोअर","दुकान"],
 "do":"{focus} ko bina awaaz ke jaancho — zyada log mute par dekhte hain",
 "dont":"Ek reel mein teen cheezein mat becho; {deliverable} ek hi idea par rakho",
 "follow":"Kya isi idea ki dusri reel ka hook bhi banaun kal ke liye?",
 "voice":"Voice mode mein caption ki pehli line aur CTA bolo, hashtag padhkar mat sunao.",
 "tip":"Saves aur shares likes se zyada kaam ke hain — aisi jaankari do jo log sambhal kar rakhein."},
"freelance-business": {"dev":["फ्रीलांस","क्लाइंट","गिग","कमाई"],
 "do":"{focus} mein daam, samay aur revision ki hadd likhit mein pakki karo",
 "dont":"Pehla client paane ke chakkar mein muft mein poora kaam mat kar do",
 "follow":"Kya {deliverable} ke saath client ko bhejne wala pehla message bhi likh dun?",
 "voice":"Voice mode mein daam aur samay saaf bolo, baaki tafseel likhit mein bhejo taaki record rahe.",
 "tip":"Chhota paid sample bade vaade se zyada bharosa banata hai — pehle chhota kaam, phir bada."},
"bolosite-shop-marketing": {"dev":["दुकान","व्हाट्सएप","किराना","मिठाई"],
 "do":"{focus} mein pehle free fayda dikhao — bolne se website, WhatsApp par order",
 "dont":"Jhoothe customer ya ginati mat ginnao; example ko example hi bolo",
 "follow":"Kya is dukaan ke liye WhatsApp status wali copy bhi banaun?",
 "voice":"Voice mode mein pitch 30 second se zyada mat kheecho — dukaandaar ke paas samay kam hai.",
 "tip":"Demo hamesha dukaandaar ki apni dukaan ke naam se karo; apna naam sunte hi bharosa ban jata hai."},
"coding": {"dev":["कोड","पाइथन","बग","वेबसाइट"],
 "do":"{focus} ko chhote hisse mein chalakar test karo, phir aage badho",
 "dont":"Error message padhe bina poora code dobara mat likho",
 "follow":"Kya is {deliverable} ke liye 2-3 test example bhi banaun?",
 "voice":"Voice mode mein code padhkar mat sunao — kya banaya aur kaise chalega, bas ye 2 line bolo.",
 "tip":"Bug aadha wahi sulajh jata hai jahan error ki pehli line dhyaan se padh li jaye."},
"web-research": {"dev":["जानकारी","खोज","बाज़ार","कीमत"],
 "do":"{focus} par kam se kam 2-3 source milao, tareekh ke saath",
 "dont":"Ek hi post/video ko pakka tathya mat mano",
 "follow":"Kya is khoj ko ek chhoti report mein badal dun faisla lene ke liye?",
 "voice":"Voice mode mein natija pehle bolo, source ke naam baad mein — ulta karne se baat kho jati hai.",
 "tip":"Jo daava sabse bada ho, usi ka source sabse pehle jaancho — wahi aksar sabse kamzor hota hai."},
"productivity": {"dev":["योजना","समय","काम","ध्यान"],
 "do":"{focus} mein aaj ke sirf 3 zaroori kaam rakho, pehla sabse mushkil",
 "dont":"20 kaam ki list banakar din shuru mat karo",
 "follow":"Kya kal ke 3 kaam bhi abhi tay karke reminder laga dun?",
 "voice":"Voice mode mein sirf pehla kaam aur uska samay bolo — poori list sunane se bojh lagta hai.",
 "tip":"Din ka pehla ghanta jeet lo, baaki din apne aap aasan lagta hai."},
"money-finance": {"dev":["पैसा","बजट","बचत","खर्च"],
 "do":"{focus} mein asal number likho — aamdani, kharch, bachat alag-alag",
 "dont":"'Double paisa' wali scheme ya bina jaanche nivesh mein mat phaso",
 "follow":"Kya mahine ke kharch ka hisaab bhi saath mein banaun taaki budget asal ho?",
 "voice":"Voice mode mein kul rakam aur bachat wali line bolo, poori table chat mein rahegi.",
 "tip":"Bachat kharch ke baad bachi rakam nahi hoti — pehle alag ki gayi rakam hoti hai."},
"learning-study": {"dev":["पढ़ाई","परीक्षा","सीखो","किताब"],
 "do":"{focus} ke baad bina dekhe khud ko sunao — wahi asal yaad hai",
 "dont":"Sirf video dekhkar 'seekh liya' mat mano, abhyaas bina seekh adhoori hai",
 "follow":"Kya isi vishay par 5 sawaal ka chhota test bhi banaun?",
 "voice":"Voice mode mein ek samay par ek hi point samjhao, phir poochho 'samajh aaya?'",
 "tip":"Galtiyon ki list hi sabse tez teacher hai — jo bhoolte ho, wahi dohrao."},
"health-habits": {"dev":["सेहत","नींद","दवा","व्यायाम"],
 "do":"{focus} ko ek chhoti aadat se shuru karo jo roz ho sake",
 "dont":"YouTube dekh kar dawa shuru ya band mat karo",
 "follow":"Kya 7 din ka record rakhne ka aasan tareeka bhi banaun?",
 "voice":"Voice mode mein aaj ka ek kadam bolo, lambi list se himmat toot ti hai.",
 "tip":"Neend, paani aur roz chalana — ye teen theek ho jayein to aadhi sehat apne aap sudhar jati hai."},
"travel": {"dev":["यात्रा","ट्रेन","होटल","टिकट"],
 "do":"{focus} mein wapsi ka plan pehle pakka karo, phir ghumna",
 "dont":"Anjaan link par ticket/hotel ka payment mat karo",
 "follow":"Kya kharch ka hisaab bhi banaun taaki budget haath se na nikle?",
 "voice":"Voice mode mein aaj ka plan 2 line mein bolo, poora itinerary chat mein rahega.",
 "tip":"Ek din khaali rakho — yatra ki sabse achhi yaadein aksar bina plan wale din mein banti hain."},
"home-family": {"dev":["घर","परिवार","राशन","सफ़ाई"],
 "do":"{focus} mein zimmedaari baanto — kaun, kab, ye likh kar rakho",
 "dont":"Sab kaam ek hi insaan ke sir mat daalo",
 "follow":"Kya hafte ka ghar-calendar bhi banaun taaki sab ko dikhe?",
 "voice":"Voice mode mein aaj ka ek ghar-kaam bolo, poori list fridge wali hai.",
 "tip":"Rashan khatm hone se pehle list banao — aakhri samay ki bhaag-daud hi sabse mehngi padti hai."},
"communication": {"dev":["संदेश","पत्र","भाषण","बात"],
 "do":"{focus} ko bhejne se pehle ek baar thande dimaag se padho",
 "dont":"Gusse mein message kabhi mat bhejo — subah wahi baat halki lagegi",
 "follow":"Kya iska ek chhota, naram version bhi banaun?",
 "voice":"Voice mode mein sandesh ka bhaav bolo, shabd-dar-shabd padhne ki zaroorat nahi.",
 "tip":"Ilzaam ki jagah tathya rakho — 'tum hamesha' ki jagah 'kal ye hua' baat bigaadta nahi."},
"data-spreadsheets": {"dev":["डेटा","शीट","हिसाब","रिपोर्ट"],
 "do":"{focus} mein total haath ke hisaab se milakar jaancho",
 "dont":"Niji data (phone/paisa) bina jaanche sabke saath share mat karo",
 "follow":"Kya is data ka chart bhi banaun taaki ek nazar mein samajh aaye?",
 "voice":"Voice mode mein sirf kul jod aur sabse bada number bolo, table chat mein hai.",
 "tip":"Ek row = ek record, ye ek niyam aadhi sheet-galtiyan khatm kar deta hai."},
"design-creative": {"dev":["डिज़ाइन","पोस्टर","लोगो","रंग"],
 "do":"{focus} ko chhote size mein jaancho — wahi asal pariksha hai",
 "dont":"Har khaali jagah bhar mat do; khaali jagah hi design ko saans deti hai",
 "follow":"Kya isi design ka dusra rang wala version bhi banaun?",
 "voice":"Voice mode mein design ka bhaav batao, rangon ke naam ginane se tasveer nahi banti.",
 "tip":"3-4 shabd ka bada text, ek tasveer, do rang — poster ka yahi jeetne wala formula hai."},
"audio-music": {"dev":["आवाज़","गाना","संगीत","रिकॉर्डिंग"],
 "do":"{focus} ko headphone lagakar suno, galti wahi pakdi jayegi",
 "dont":"Copyrighted gaana bina ijazat video/audio mein mat lagao",
 "follow":"Kya recording ki quality jaanchne ki chhoti checklist bhi dun?",
 "voice":"Voice mode mein awaaz dheere aur saaf rakho, music awaaz se hamesha halka.",
 "tip":"Shant kamra mehnge mic se zyada kaam karta hai — pehle jagah, phir saaman."},
"translation-language": {"dev":["अनुवाद","भाषा","शब्द","हिंदी"],
 "do":"{focus} mein bhaav badlo, naam/number/tareekh dobara milao",
 "dont":"Muhavare ko shabd-dar-shabd mat badlo, matlab bigad jayega",
 "follow":"Kya mushkil shabdon ki chhoti suchi bhi banaun seekhne ke liye?",
 "voice":"Voice mode mein anuvaad zor se padho — jo bolne mein atke, wahi sudharna hai.",
 "tip":"Achha anuvaad woh hai jo padhne wale ko lage ki asal mein usi bhasha mein likha tha."},
"security-authorized": {"dev":["सुरक्षा","पासवर्ड","बग","खाता"],
 "do":"{focus} sirf apne account ya likhit ijazat wale scope mein karo",
 "dont":"Asli user ka data kabhi mat chhuo, chahe dikh bhi raha ho",
 "follow":"Kya report likhne ka saaf dhancha bhi banaun saboot ke saath?",
 "voice":"Voice mode mein khatra aur bachaav 2 line mein bolo, tafseel likhit report mein rakho.",
 "tip":"Scope padhna hi aadhi suraksha hai — ijazat ki hadd ke bahar ka kadam sabse mehnga padta hai."},
"legal-admin": {"dev":["कागज़","आधार","फॉर्म","प्रमाण"],
 "do":"{focus} mein asal kagaz, photo aur copy — teeno sambhal kar rakho",
 "dont":"Dalal ko bina raseed paisa mat do, aur jhootha kagaz kabhi nahi",
 "follow":"Kya kagazon ki checklist bhi banaun taaki daftar mein chakkar na lage?",
 "voice":"Voice mode mein agla kadam aur aakhri tareekh bolo, poori list chat mein rahegi.",
 "tip":"Har sarkari kaam mein raseed/number hi asal saboot hai — bina uske kaam hua hi nahi mana jata."},
"career-jobs": {"dev":["नौकरी","रिज़्यूमे","इंटरव्यू","करियर"],
 "do":"{focus} mein sach rakho, har point ke saath asal kaam ka namuna",
 "dont":"Naukri ke naam par pehle paisa kabhi mat do",
 "follow":"Kya interview ke 5 aam sawaal ke jawab bhi taiyaar karun?",
 "voice":"Voice mode mein apna parichay 30 second mein bolne ka abhyaas karo — wahi pehla asar hai.",
 "tip":"Resume mein zimmedaari nahi, natija likho — 'kaam kiya' ki jagah 'itna sudhaar hua'."},
"shopping-consumer": {"dev":["खरीदारी","कीमत","बाज़ार","तोहफ़ा"],
 "do":"{focus} se pehle 2-3 jagah daam aur return niyam milao",
 "dont":"Bahut saste ke chakkar mein anjaan link par payment mat karo",
 "follow":"Kya budget ke hisaab se chhoti suchi bhi banaun?",
 "voice":"Voice mode mein sabse sahi vikalp aur uski wajah bolo, poori tulna chat mein hai.",
 "tip":"Bill sambhal kar rakho — warranty aur return dono usi kagaz se chalte hain."},
"personal-growth": {"dev":["आदत","लक्ष्य","डायरी","आत्मविश्वास"],
 "do":"{focus} ko itna chhota rakho ki bura din bhi use rok na sake",
 "dont":"Ek din chootne par poori aadat mat chhodo",
 "follow":"Kya roz ka record rakhne ka aasan tareeka bhi banaun?",
 "voice":"Voice mode mein aaj ka ek chhota kadam bolo — himmat wahi se banti hai.",
 "tip":"Aadat taakat se nahi, aasani se banti hai — kadam itna chhota rakho ki mana karna mushkil ho."},
"tech-devices": {"dev":["फ़ोन","मोबाइल","कंप्यूटर","बैटरी"],
 "do":"{focus} se pehle backup pakka karo, phir setting badlo",
 "dont":"OTP/password bank ya company ke naam par kisi ko mat do",
 "follow":"Kya phone ki suraksha jaanch ki checklist bhi dun?",
 "voice":"Voice mode mein ek samay par ek kadam bolo, 'hua kya?' poochh kar aage badho.",
 "tip":"Restart aur update — aadhi device-pareshaani inhi do se theek ho jati hai."},
"ai-agent-ops": {"dev":["एजेंट","प्रॉम्प्ट","स्किल","याद"],
 "do":"{focus} mein kaam, maksad aur hadd — teeno saaf likho",
 "dont":"Agent ko password/OTP kabhi mat do, chahe kaam kitna bhi zaroori ho",
 "follow":"Kya is kaam ka chhota test bhi banaun taaki natija jaanch sakein?",
 "voice":"Voice mode mein brief chhota rakho — ek kaam, ek maksad, bas.",
 "tip":"Agent utna hi achha hai jitna saaf brief — aadha kaam brief mein hi ho jata hai."},
}

# Chaining: har category ki ek related category — teesri related skill wahan se.
RELATED_CAT = {
 "hindi-writing": "youtube-video", "youtube-video": "instagram-social",
 "instagram-social": "bolosite-shop-marketing", "freelance-business": "money-finance",
 "bolosite-shop-marketing": "instagram-social", "coding": "ai-agent-ops",
 "web-research": "productivity", "productivity": "personal-growth",
 "money-finance": "freelance-business", "learning-study": "personal-growth",
 "health-habits": "personal-growth", "travel": "money-finance",
 "home-family": "money-finance", "communication": "career-jobs",
 "data-spreadsheets": "money-finance", "design-creative": "instagram-social",
 "audio-music": "youtube-video", "translation-language": "learning-study",
 "security-authorized": "coding", "legal-admin": "money-finance",
 "career-jobs": "communication", "shopping-consumer": "money-finance",
 "personal-growth": "productivity", "tech-devices": "security-authorized",
 "ai-agent-ops": "coding",
}

def estimate_output(deliverable):
    """Deliverable ke shabdon se output lambai + samay ka andaza."""
    d = deliverable.lower()
    if any(w in d for w in ("full", "document", "bible", "report", "audit",
                            "outline", "calendar", "map", "plan")):
        return "400-800 shabd", "10-20 minute"
    if any(w in d for w in ("message", "caption", "title", "hook", "wish",
                            "note", "pitch", "script", "draft", "copy")):
        return "80-250 shabd", "2-5 minute"
    if any(w in d for w in ("list", "options", "ideas", "table", "sheet",
                            "checklist", "template", "guide", "steps")):
        return "200-450 shabd", "5-10 minute"
    return "200-400 shabd", "5-10 minute"


# Hindi shabd -> English trigger shabd (matching behtar karne ke liye)
EN_TRIGGER = {
 "kahani":"story","hook":"hook","kirdaar":"character","dialogue":"dialogue",
 "episode":"episode","khalnayak":"villain","twist":"twist","scene":"scene",
 "video":"video","thumbnail":"thumbnail","title":"title","caption":"caption",
 "reel":"reel","dukaan":"shop","graahak":"customer","bikri":"sales",
 "paisa":"money","bachat":"saving","kharch":"expense","budget":"budget",
 "naukri":"job","resume":"resume","interview":"interview","padhai":"study",
 "sehat":"health","neend":"sleep","safar":"travel","yatra":"travel",
 "ghar":"home","parivaar":"family","photo":"photo","tasveer":"image",
 "awaaz":"voice","gaana":"song","anuvaad":"translation","bhasha":"language",
 "suraksha":"security","password":"password","kagaz":"document",
 "form":"form","khana":"food","samay":"time","kaam":"work",
 "likhna":"writing","seekho":"learn","banana":"make","samjho":"understand",
 "jaanch":"check","report":"report","list":"list","plan":"plan",
 "shuruaat":"beginner","sudhar":"improve","galti":"mistake",
}
STOP = {"kya","kaise","karo","karna","wala","wali","liye","aur","bhi","hai",
        "hain","mein","par","se","ko","ka","ki","ke","ek","ye","woh","apna",
        "apni","roz","kuch","bahut","bina","saath","pehle","baad","khaas"}

def spelling_variants(word):
    """Aam Hinglish spelling variants: kahaani->kahani, duukaan->dukaan..."""
    out = set()
    v = re.sub(r"aa+", "a", word); v = re.sub(r"ee+", "i", v)
    v = re.sub(r"oo+", "u", v)
    if v != word: out.add(v)
    if word.endswith("a") and len(word) > 3: out.add(word + "a")
    return out

def make_triggers(title, focus, category):
    words = [w for w in re.findall(r"[a-z]+", (title + " " + focus).lower())
             if len(w) > 2 and w not in STOP]
    triggers = [title.lower()]
    seen = {title.lower()}
    phrase = focus.lower().strip()
    if 2 <= len(phrase.split()) <= 5 and phrase not in seen:
        triggers.append(phrase); seen.add(phrase)
    for w in words:
        for cand in [w, EN_TRIGGER.get(w, "")] + sorted(spelling_variants(w)):
            if cand and cand not in seen and len(triggers) < 14:
                seen.add(cand); triggers.append(cand)
    cat = category.replace("-", " ")
    if cat not in seen: triggers.append(cat); seen.add(cat)
    for w in category.split("-"):  # chhote title wali skill mein bhi kaafi triggers
        if w not in seen and len(triggers) < 14:
            seen.add(w); triggers.append(w)
    # v1.1: Devanagari triggers — title/focus ke shabdon ki Hindi lipi +
    # category ke khaas Devanagari shabd, taaki "कहानी का हुक" jaisi
    # query bhi sahi skill se match ho.
    own_dev = 0
    for w in words:
        dev = DEV_WORD.get(w)
        if dev and dev not in seen and len(triggers) < 22:
            seen.add(dev); triggers.append(dev); own_dev += 1
    # Direction wale phrase ki Devanagari lipi bhi (anuvaad ki disha
    # galat skill na chune): "english se hindi" -> "अंग्रेज़ी से हिंदी".
    for roman_phrase, dev_phrase in DEV_PHRASE.items():
        if roman_phrase in (title + " " + focus).lower() \
                and dev_phrase not in seen and len(triggers) < 22:
            seen.add(dev_phrase); triggers.append(dev_phrase)
    # Category ke Devanagari shabd har skill ko — "नौकरी के लिए रिज़्यूमे"
    # jaisi query mein category shabd hi sahi skill tak le jata hai.
    for dev in ROUND3[category]["dev"]:
        if dev not in seen and len(triggers) < 22:
            seen.add(dev); triggers.append(dev)
    return triggers


def slugify(text):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s

def _word_set(text):
    return {w for w in re.findall(r"[a-z]+", text.lower())
            if len(w) > 2 and w not in STOP}

def related_skills(skill, catalog):
    """Agla kadam: same category se 2 sabse milti-julti + related category se 1.
    Milna title/focus ke saajha shabdon se napta hai; barabari par catalog
    order. Hamesha asli slugs, khud ko kabhi nahi."""
    mine = _word_set(skill["title"] + " " + skill["focus"])
    # Aam shabd (kahani/video/paisa) har skill mein hain — unka wazan kam,
    # khaas shabd (hook/cliffhanger/emi) ka zyada, taaki chaining asal
    # kaam se jude, sirf category ke aam shabd se nahi.
    df = {}
    for s in catalog:
        for w in _word_set(s["title"] + " " + s["focus"]):
            df[w] = df.get(w, 0) + 1
    def ranked(pool):
        scored = []
        for i, other in enumerate(pool):
            if other["slug"] == skill["slug"]:
                continue
            overlap = sum(1.0 / df[w] for w in
                          mine & _word_set(other["title"] + " " + other["focus"]))
            scored.append((-overlap, i, other))
        return [o for _, _, o in sorted(scored, key=lambda x: (x[0], x[1]))]
    same = ranked([s for s in catalog if s["category"] == skill["category"]])
    rel_cat = RELATED_CAT.get(skill["category"], skill["category"])
    related = ranked([s for s in catalog if s["category"] == rel_cat])
    picks = same[:2]
    for cand in related:
        if cand["slug"] not in {p["slug"] for p in picks}:
            picks.append(cand)
            break
    if len(picks) < 3:  # related category bhi wahi nikli to same se teesri
        for cand in same[2:]:
            if cand["slug"] not in {p["slug"] for p in picks}:
                picks.append(cand)
                break
    assert len(picks) == 3, (skill["slug"], picks)
    return picks

def main():
    skills_dir = ROOT / "skills"
    skills_dir.mkdir(exist_ok=True)
    # Pass 1: poora catalog banao taaki chaining asli slugs chun sake.
    catalog = []
    seen = set()
    for category, (steps, safety, items) in DATA.items():
        assert len(items) == 32, (category, len(items))
        for entry in items:
            title, focus, deliverable = [p.strip() for p in entry.split("|")]
            slug = slugify(title)
            assert slug not in seen, slug
            seen.add(slug)
            catalog.append({"slug": slug, "title": title, "focus": focus,
                            "deliverable": deliverable, "category": category})
    assert len(catalog) == 800, len(catalog)
    for old in skills_dir.iterdir():  # clear category dirs, keep README.md
        if old.is_dir():
            shutil.rmtree(old)
    index = []
    for skill in catalog:
        category = skill["category"]
        steps, safety, _items = DATA[category]
        inputs, template, checklist, mistakes = EXTRA[category]
        title, focus, deliverable, slug = (skill["title"], skill["focus"],
                                          skill["deliverable"], skill["slug"])
        cat_dir = skills_dir / category
        cat_dir.mkdir(parents=True, exist_ok=True)
        desc = f"{title}: {focus}. Jab user ko {focus} ho, ye skill use karo."
        triggers = make_triggers(title, focus, category)
        next_picks = related_skills(skill, catalog)
        next_slugs = [p["slug"] for p in next_picks]
        output_length, time_estimate = estimate_output(deliverable)
        inputs_md = "\n".join(f"- {q}" for q in inputs)
        workflow = [
            f"Pehle ye jaankari pakki karo (na mile to ek sawaal poochho, andaza mat lagao): {inputs[0]}",
        ]
        for i, s in enumerate(steps):
            tie = [f"khaas taur par {focus} par dhyaan do",
                   f"ye kadam {focus} ko seedha asar karta hai",
                   f"yahan {title.lower()} ki asal taakat hai",
                   f"{deliverable} ki neev yahi kadam hai",
                   f"ant mein {focus} dobara jaancho"][i % 5]
            workflow.append(f"{s} — {tie}.")
        workflow.append(f"Deliverable taiyaar karo: **{deliverable}**. Phir neeche wali quality checklist se khud jaancho, jo point fail ho use theek karke hi jawab do.")
        steps_md = "\n".join(f"{i+1}. {s}" for i, s in enumerate(workflow))
        template_md = "\n".join(template)
        example_md = "\n".join(
            line.format(title=title, focus=focus, deliverable=deliverable)
            for line in EXAMPLE[category])
        checklist_md = "\n".join(f"- [ ] {c}" for c in checklist + [
            f"Deliverable poora hai: {deliverable}?",
            f"Kaam {focus} par kendrit hai, idhar-udhar to nahi bhatka?",
        ])
        mistakes_md = "\n".join(f"- {m}" for m in mistakes)
        r3 = ROUND3[category]
        def _fill(text):
            return text.format(title=title, focus=focus, deliverable=deliverable)
        do_dont_pairs = [
            (f"{focus} ko pehle ek line mein pakdo, phir {deliverable} banao — "
             f"beech mein kaam badlo mat",
             f"{mistakes[0]} — ye {title.lower()} ki sabse aam galti hai"),
            (_fill(r3["do"]), _fill(r3["dont"])),
            (f"Jawab se pehle quality checklist ka pehla point jaancho: {checklist[0]}",
             f"{mistakes[1]} — checklist fail ho to jawab aage mat badhao"),
        ]
        do_dont_md = "\n".join(
            f"- ✅ **Ye karo:** {do}\n- ❌ **Ye mat karo:** {dont}"
            for do, dont in do_dont_pairs)
        follow_md = "\n".join([
            f"1. {_fill(r3['follow'])}",
            f"2. Kya {deliverable} ko aur chhota/tez version mein bhi banaun, "
            f"ya pehle isey istemal karke dekho ge?",
        ])
        voice_md = _fill(r3["voice"])
        tip_md = _fill(r3["tip"])
        next_md = "\n".join(
            f"- `{p['slug']}` ({p['title']}, {p['category']}) — iske baad "
            f"{p['focus']} par kaam aaye to ye skill lo, user ko ek line mein sujhao."
            for p in next_picks)
        body = f"""---
name: {slug}
title: {title}
description: {desc}
category: {category}
triggers: [{", ".join(triggers)}]
next_skills: [{", ".join(next_slugs)}]
output_length: {output_length}
time_estimate: {time_estimate}
---

# {title}

## Kab use karein
Jab user ko **{focus}** ki zaroorat ho. Ye skill usi kaam ke liye hai — agar user ka kaam isse alag hai to dusri skill chuno, zabardasti ye mat lagao.

## Pehle ye jaano (input)
{inputs_md}
Jo jaankari na mile, ek chhota sawaal poochho. Bina pooche andaza lagakar lamba jawab mat do.

## Workflow (kadam-dar-kadam)
{steps_md}

## Ready template / example
{template_md}

Namuna bharav — "{title}" ke liye: upar wale template mein apni asal jaankari bharo, khaali jagah [ ] mein jo likha hai wahi badalna hai. Deliverable: **{deliverable}**.

## Namuna jawab (worked example)
Ye sirf namuna hai — achhe jawab ka aakaar dikhane ke liye. Asal jawab user ki asal jaankari se banao, namune ke shabd copy mat karo.
{example_md}

## Level ke hisaab se (shuruaati / tajurbe wala)
- **Shuruaati (beginner):** simple bhasha, ek hi namuna, {deliverable} ka chhota roop pehle do. Mushkil shabd aaye to ek line mein samjhao, aur ant mein ek aasan agla kadam do.
- **Tajurbe wala (advanced):** 2-3 options ki tulna do, {focus} ke kinare wale mamle (edge case) aur aam galtiyon par khaas dhyaan do, checklist sakhti se lagao. Lambai user ki maang par rakho.

## Quality checklist (jawab se pehle jaancho)
{checklist_md}

## Aam galtiyan (inse bacho)
{mistakes_md}

## Ye karo / Ye mat karo (Do / Don't)
{do_dont_md}

## Aage ke sawaal (follow-up suggestions)
Jawab ke ant mein user ko inmein se **ek** sawaal sujhao (dono ek saath mat thopo) — baatcheet aage badhegi aur kaam adhoora nahi rahega:
{follow_md}

## Voice mode (bolkar jawab)
{voice_md} Voice jawab 2-3 line ka rakho: pehle asal natija, phir ek wajah ya agla kadam. Lambi list, table aur hashtag bolkar mat sunao — woh chat mein likhe rahenge.

## Expert tip
💡 {tip_md}

## Output format
Deliverable: **{deliverable}**. Jawab Hinglish mein, saaf headings ke saath, pehle asal kaam phir samjhaya hua hissa. Ant mein ek chhota "agla kadam" batao jo user aaj hi kar sake.
Lambai ka andaza: {output_length} · Samay ka andaza: {time_estimate} (user zyada/kam maange to usi hisaab se badlo).

## Agla kadam (related skills)
{next_md}
Jawab ke ant mein inmein se sabse kaam ki ek skill ek line mein sujha sakte ho — zabardasti nahi, aur ek saath teeno kabhi mat thopo.

## Safety limits
{safety} Pakki jaankari na ho to saaf bolo ki ye andaza hai. Paisa, publish, ya kisi ko message bhejne wala kadam user ki haan ke bina mat uthao.
"""
        (cat_dir / f"{slug}.md").write_text(body, encoding="utf-8")
        index.append({"name": slug, "title": title, "category": category,
                      "description": desc, "triggers": triggers,
                      "next_skills": next_slugs,
                      "output_length": output_length,
                      "time_estimate": time_estimate,
                      "path": f"skills/{category}/{slug}.md"})
    assert len(index) == 800, len(index)
    (skills_dir / "index.json").write_text(json.dumps(
        {"total": len(index), "categories": {c: 32 for c in DATA}, "skills": index},
        ensure_ascii=False, indent=1), encoding="utf-8")
    lines = ["# Skills Index — 800 skills", ""]
    for category in DATA:
        lines.append(f"## {category} (32)")
        lines += [f"- [{s['title']}]({s['path'].removeprefix('skills/')}) — `{s['name']}`" for s in index if s["category"] == category]
        lines.append("")
    (skills_dir / "index.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"OK: {len(index)} skills, {len(DATA)} categories")

if __name__ == "__main__":
    main()
