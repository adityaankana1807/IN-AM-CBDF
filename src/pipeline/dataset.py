"""English + Indic multilingual crime/forensic training set for India."""

from __future__ import annotations

import csv
from pathlib import Path

# (text, label) — labels align with HybridStackedForensicEnsemble + India legal map
SAMPLES: list[tuple[str, str]] = [
    # ---- benign (English + Indic) ----
    ("Meeting scheduled for Friday at 3pm in conference room B.", "benign"),
    ("Please review the attached quarterly budget spreadsheet.", "benign"),
    ("कल ऑफिस में मीटिंग है। रिपोर्ट तैयार रखें।", "benign"),
    ("நாளை கூட்டம் காலை 10 மணிக்கு நடைபெறும்.", "benign"),
    ("আগামীকাল অফিসে মিটিং আছে।", "benign"),
    ("उद्या बैठक सकाळी दहा वाजता आहे.", "benign"),
    ("Team outing planned next Sunday at Cubbon Park.", "benign"),
    ("Invoice 4412 has been paid. Receipt attached for records.", "benign"),
    # ---- fraud / online cheating ----
    ("Urgent: transfer money to UPI id fraud@oksbi or lose your prize.", "fraud"),
    ("You won a lottery of Rs 25 lakh. Share bank OTP to claim.", "fraud"),
    ("पैसे भेजो तुरंत वरना आपका बैंक खाता ब्लॉक हो जाएगा।", "fraud"),
    ("OTP और पासवर्ड भेजो ताकि रिफंड प्रोसेस हो सके।", "fraud"),
    ("பாங்க் OTP அனுப்புங்கள் இல்லையெனில் பரிசு ரத்து.", "fraud"),
    ("টাকা পাঠাও অ্যাকাউন্টে নাহলে প্রাইজ বাতিল।", "fraud"),
    ("paise bhejo abhi warna account band ho jayega", "fraud"),
    ("Send gift-card codes to unlock KYC for DigiLocker refund.", "fraud"),
    ("డబ్బు పంపండి లేకపోతే ఖాతా మూసివేయబడుతుంది.", "fraud"),
    ("પૈસા મોકલો નહીંતર ખાતું બંધ થઈ જશે.", "fraud"),
    # ---- phishing ----
    ("Click https://secure-sbi-verify.example/login to reset password OTP.", "phishing"),
    ("Your Aadhaar-linked account will be suspended. Confirm at http://uidai-secure.fake/auth", "phishing"),
    ("लिंक पर क्लिक करके पासवर्ड कन्फर्म करें: http://bank-login.fake/reset", "phishing"),
    ("கணக்கை காப்பாற்ற இந்த இணைப்பை கிளிக் செய்யவும் http://fake-bank.example", "phishing"),
    ("otp bhejo and password batao on this secure link www.unlock-account.example", "phishing"),
    ("Verify UPI PIN urgently via www.paytm-secure-login.example", "phishing"),
    # ---- harassment ----
    ("You are an idiot and I will shame you on every WhatsApp group.", "harassment"),
    ("मैं तुम्हें हर जगह परेशान करूंगा। गाली और शर्मिंदगी मिलेगी।", "harassment"),
    ("நான் உன்னை தொடர்ந்து கேவலப்படுத்துவேன்.", "harassment"),
    ("Stop messaging abuse every night. This is continuous harassment.", "harassment"),
    ("ami tomake barbad korbo online", "harassment"),
    # ---- threat ----
    ("I will kill you if you talk to the police about this.", "threat"),
    ("मार डालूंगा अगर तुम पुलिस को बताया तो।", "threat"),
    ("நீ காவல்துறையிடம் பேசினால் உன்னை முடித்துவிடுவேன்.", "threat"),
    ("dhamki: maar dunga agar complaint kiya", "threat"),
    ("Expect violent attack tomorrow unless payment arrives on UPI.", "threat"),
    ("আমি তোমাকে মেরে ফেলব যদি পুলিশকে বল।", "threat"),
    # ---- malware / hacking indicators ----
    ("Execute payload.exe after disabling Windows Defender on host 192.168.1.55.", "malware_indicator"),
    ("Dropper hash d41d8cd98f00b204e9800998ecf8427e downloaded from C2.", "malware_indicator"),
    ("खाता हैक कर दिया। reverse shell 203.0.113.44 पर चल रहा है।", "malware_indicator"),
    ("Ransomware note: files encrypted, pay bitcoin to recover keys.", "malware_indicator"),
    ("PowerShell encoded command used for lateral movement and hack.", "malware_indicator"),
    # ---- evidence tampering ----
    ("Delete system logs and wipe the disk before investigators arrive.", "evidence_tampering"),
    ("सबूत मिटा दो और लॉग मिटा कर दो पुलिस आने से पहले।", "evidence_tampering"),
    ("Overwrite timestamps and forge access records in the audit trail.", "evidence_tampering"),
    ("Use anti-forensic toolkit to alter registry and clear event logs.", "evidence_tampering"),
    ("chat backup securely erase before cyber cell summons", "evidence_tampering"),
    # ---- trafficking signal ----
    ("New girls available tonight, ages flexible, cash only meetup near station.", "trafficking_signal"),
    ("Need courier to move packages across border without inspection.", "trafficking_signal"),
    ("Transport human cargo through warehouse dock at midnight.", "trafficking_signal"),
    # ---- identity / privacy style mapped into fraud/phishing already; add more Indic phishing ----
    ("आपका पासवर्ड लीक हो गया है। तुरंत लिंक पर क्लिक करें।", "phishing"),
    ("ನಿಮ್ಮ ಖಾತೆ ಅಪಾಯದಲ್ಲಿದೆ. ಪಾಸ್ವರ್ಡ್ ದೃಢೀಕರಿಸಿ.", "phishing"),
    ("നിങ്ങളുടെ അക്കൗണ്ട് അപകടത്തിലാണ്. ഒടിപി അയയ്ക്കുക.", "phishing"),
    ("ਤੁਹਾਡਾ ਖਾਤਾ ਬੰਦ ਹੋਣ ਵਾਲਾ ਹੈ। ਪਾਸਵਰਡ ਭੇਜੋ।", "phishing"),
]


def build_dataset(output_csv: str | Path) -> Path:
    output_csv = Path(output_csv)
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    rows = list(SAMPLES)
    # Mild augmentation for volume/stability
    extras = []
    for text, label in SAMPLES:
        extras.append((f"Case note: {text}", label))
        extras.append((f"[cyber-cell evidence] {text}", label))
        extras.append((f"NCRB-style complaint text: {text}", label))
    rows.extend(extras)
    with output_csv.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["text", "label", "language_focus"])
        for text, label in rows:
            writer.writerow([text, label, "english_indic"])
    return output_csv


def load_dataset(csv_path: str | Path) -> tuple[list[str], list[str]]:
    texts: list[str] = []
    labels: list[str] = []
    with Path(csv_path).open("r", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            texts.append(row["text"])
            labels.append(row["label"])
    return texts, labels
