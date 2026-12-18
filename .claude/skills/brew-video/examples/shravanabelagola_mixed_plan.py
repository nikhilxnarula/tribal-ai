"""Shot plan v2 of the Shravanabelagola short: real photos and footage mixed with scenes drawn in code.

The user (2026-12-16): the first cut kept showing the statue and never showed the story. This version keeps
the narration and the approved photo look, and draws the beats no photograph shows: the ruler rising to
58 feet, the history scroll, the Ganga banner at dawn, the statue emerging from the rock, creepers growing on
the legs, Rishabhdev's family tree, the crown turning to dust, the crown left behind, the penance time-lapse,
the temples lighting up on Chandragiri, the monks' night journey, the abhishek pours, the globe of pilgrims.
v1 (photos only, approved 2026-12-08) is plan_v1_photos_only.py.
"""
import sys

sys.path.insert(0, r"D:/tribal-ai/.claude/skills/brew-video/scripts")
from planlib import B, CLIP, LOW, MAP, MID, SC, S, UP, build  # noqa: E402

PIN = (732 / 1280, 1460 / 1815)  # Shravanabelagola (12.859 N, 76.487 E) on the Hassan locator map

SEQ = {
    "L01": ([S("0352", 1.0, (0.5, 0.52, 1.0), (0.5, 0.44, 1.16), fade=0, dust=0.8, glow="tr"),
             S("0293", 1.0, (0.5, 0.3, 1.78), (0.5, 0.3, 1.6), glow="tl", glow_amt=0.3)],
            [B("maroon", ["लगभग 1,000 साल पहले"], 70, LOW, at=0.35, dur=3.2),
             B("maroon", ["एक ही विशाल चट्टान"], 74, LOW, on=1, at=0.3)]),
    # the real statue with a gold ruler rising beside it to the top of the head
    "L02": ([S("0135", 1.0, (0.5, 0.5, 1.0), (0.5, 0.5, 1.03), fade=0.35, glow="tr",
               overlay=("ruler", {"x": 0.13, "base": 0.785, "top": 0.115, "feet": 58, "start": 0.15, "grow": 1.5}))],
            [B("maroon", ["58 फीट"], 130, 1420, at=0.9)]),
    "L03": ([S("0014", 1.0, (0.5, 0.5, 1.04), (0.5, 0.42, 1.18), fade=0.35, dust=0.7),
             S("0302", 1.0, (0.5, 0.62, 1.18), (0.5, 0.52, 1.02), fade=0.35)],
            [B("maroon", ["हर 12 साल"], 104, UP, at=0.4, dur=2.5),
             B("tag", ["लाखों श्रद्धालु"], 56, LOW, on=1, at=0.3)]),
    # the hook question over the sunburst, then a history scroll unrolling by lamplight
    "L04": ([S("0174", 0.9, (0.56, 0.5, 1.0), (0.56, 0.52, 1.12), fade=0.3, dust=0.9),
             SC("scroll", 1.0, dust=0.3, photo="images/graded/0134.jpg")],
            [B("maroon", ["श्रवणबेलगोला"], 96, 300, at=0.9),
             B("tag", ["भगवान बाहुबली की प्रतिमा का इतिहास?"], 50, 450, at=1.6)]),
    "L05": ([MAP(frac=1.15, a=(0.55, 0.5, 1.0), b=(0.53, 0.78, 2.4), pin=PIN, pin_t=1.3, zoom_dur=2.2),
             S("0458", 1.0, (0.32, 0.5, 1.0), (0.6, 0.5, 1.04), glow="tr")],
            [B("maroon", ["कर्नाटक • हासन जिला"], 66, UP - 40, at=0.2, dur=3.6),
             B("tag", ["श्रवणबेलगोला"], 54, 1190, x=676, at=2.15, dur=1.4, shine=False),
             B("tag", ["प्राचीन और पवित्र जैन तीर्थ"], 50, LOW, at=4.4)]),
    # the hill, then real footage climbing to the summit wall
    "L06": ([S("1008", 1.0, (0.5, 0.56, 1.0), (0.5, 0.44, 1.22)),
             CLIP("v01steps", 1.1, start=1.4, glow="tl")],
            [B("maroon", ["विंध्यगिरि पहाड़ी"], 84, UP, at=0.3, dur=3.4),
             B("tag", ["शिखर पर विराजमान"], 50, LOW, on=1, at=0.6)]),
    # 981 on the old photograph, then the Ganga kingdom's elephant banner over the hill and its boulder at dawn
    "L07": ([S("0351", 0.85, (0.42, 0.48, 1.0), (0.42, 0.42, 1.12), dust=0.3),
             SC("chamundaraya", 1.15, dust=0.3)],
            [B("parchment", ["981 ईस्वी"], 104, LOW, at=0.5, dur=3.0),
             B("tag", ["पश्चिमी गंग वंश • राजा राचमल्ल"], 52, 1420, on=1, at=0.1, dur=2.2),
             B("maroon", ["मंत्री और सेनापति", "चामुंडराय"], 70, 1400, on=1, at=2.4)]),
    # the real statue emerging from a drawn boulder as sculptors chip it away, then the carved feet
    "L08": ([S("0293", 1.6, (0.5, 0.42, 1.16), (0.5, 0.47, 1.04), dust=0.3,
               overlay=("carve", {"from": 0.13, "to": 0.58})),
             S("0064", 1.0, (0.5, 0.58, 1.0), (0.5, 0.52, 1.14))],
            [B("maroon", ["एक ही ग्रेनाइट चट्टान"], 72, LOW + 60, at=2.0)]),
    "L09": ([S("0071", 1.0, (0.5, 0.45, 1.2), (0.5, 0.5, 1.0), glow="tl"),
             S("0305", 0.9, (0.5, 0.42, 1.06), (0.5, 0.4, 1.2), dust=0.6)],
            [B("maroon", ["कायोत्सर्ग मुद्रा"], 86, LOW, at=0.6, dur=2.4),
             B("tag", ["ध्यानमग्न"], 62, LOW, on=1, at=0.3)]),
    # creepers growing up the real statue's legs
    "L10": ([S("0049", 1.25, (0.5, 0.6, 1.08), (0.5, 0.52, 1.16), dust=0.4,
               overlay=("vines", {"legs": [[0.24, 0.17], [0.72, 0.18]], "y0": 0.74, "y1": 0.02, "turns": 2.0,
                                  "start": 0.15, "grow": 3.3})),
             S("0250", 1.0, (0.5, 0.62, 1.2), (0.5, 0.4, 1.2))],
            [B("tag", ["पैरों और भुजाओं पर लताएँ"], 50, LOW, at=0.4, dur=3.2),
             B("maroon", ["लंबी और कठोर तपस्या"], 72, LOW, on=1, at=0.3)]),
    # the manuscript, then Rishabhdev's family as a tree of gold medallions
    "L11": ([S("L022", 0.9, (0.5, 0.44, 1.0), (0.58, 0.44, 1.4), dust=0.4),
             SC("family", 1.75, dust=0.3)],
            [B("parchment", ["जैन मान्यता के अनुसार"], 64, LOW, at=0.15, dur=2.6),
             B("tag", ["प्रथम तीर्थंकर भगवान ऋषभदेव"], 50, 815, on=1, at=0.5),
             B("tag", ["भरत चक्रवर्ती"], 50, 1395, x=290, on=1, at=1.6),
             B("tag", ["बाहुबली"], 54, 1395, x=790, on=1, at=2.1),
             B("maroon", ["भरत चक्रवर्ती के छोटे भाई"], 60, 290, on=1, at=2.8)]),
    # the duels in a temple painting, Bharat's chakra circling Bahubali, then the crown crumbling into dust
    "L12": ([S("L004", 0.93, (0.5, 0.46, 1.0), (0.5, 0.44, 1.1), dust=0.3),
             SC("chakra", 1.12, fade=0.4, dust=0.3),
             SC("crowndust", 0.95, fade=0.4, dust=0.2, dissolve_at=0.3)],
            [B("maroon", ["भरत से संघर्ष"], 84, UP - 60, at=0.3, end_on=2),
             B("tag", ["संसार की नश्वरता का एहसास"], 56, 1400, on=2, at=0.15)]),
    # the crown left on the rock with footprints into the forest, then the penance time-lapse
    "L13": ([SC("renounce", 1.0, dust=0.3),
             SC("penance", 1.05, dust=0.3, fig_h=380, vines_from=0.05, vines_to=0.9, cycles=1.0)],
            [B("maroon", ["राजपाट का त्याग"], 82, UP, at=0.2, dur=2.7),
             B("maroon", ["मोक्ष के लिए कठोर तपस्या"], 64, UP, on=1, at=0.2)]),
    # real footage from the hilltop: the town, the tank and Chandragiri across
    "L14": ([CLIP("v02chandragiri", 1.0, start=0.2, fade=0.2, dust=0.5, glow="tr", glow_amt=0.3)],
            [B("gold", ["लेकिन..."], 140, UP + 60, at=0.0, display=True),
             B("maroon", ["सिर्फ यह विशाल प्रतिमा ही नहीं!"], 60, LOW - 80, at=1.4)]),
    # pan from the statue's hill to Chandragiri, whose temples light up one by one
    "L15": ([SC("twohills", 1.3, dust=0.3, hold=0.08),
             S("0986", 0.8, (0.36, 0.52, 1.0), (0.5, 0.5, 1.08), glow="tl")],
            [B("maroon", ["चंद्रगिरि पहाड़ी"], 86, UP, at=1.0, dur=2.4),
             B("maroon", ["लगभग 14 प्राचीन बसदियाँ"], 66, UP, at=3.6)]),
    "L16": ([S("0812", 1.0, (0.5, 0.45, 1.18), (0.5, 0.5, 1.0)),
             S("1014", 1.0, (0.5, 0.55, 1.2), (0.5, 0.5, 1.02), glow="tc", glow_amt=0.25)],
            [B("tag", ["भगवान शांतिनाथ"], 58, LOW, at=0.4, dur=2.3),
             B("tag", ["भगवान पार्श्वनाथ"], 58, LOW, on=1, at=0.3)]),
    # the basadi and the cave, then the acharya and his disciple walking by moonlight
    "L17": ([S("0943", 0.95, (0.5, 0.5, 1.0), (0.5, 0.5, 1.12)),
             S("0915", 0.85, (0.75, 0.55, 1.0), (0.66, 0.52, 1.08), glow="tr"),
             SC("journey", 1.45, dust=0.2)],
            [B("maroon", ["चंद्रगुप्त बसदी"], 86, UP, at=0.3, on=0, end_on=1),
             B("maroon", ["भद्रबाहु गुफा"], 86, UP, on=1, at=0.3, end_on=2),
             B("tag", ["सम्राट चंद्रगुप्त मौर्य", "आचार्य भद्रबाहु"], 54, UP, on=2, at=0.4)]),
    "L18": ([S("0278", 1.0, (0.5, 0.42, 1.18), (0.5, 0.5, 1.02), fade=0.25, dust=0.8, glow="tr")],
            [B("maroon", ["सबसे भव्य आयोजन"], 84, LOW, at=0.4)]),
    # the real abhishek, then drawn pots pouring milk, curd, saffron and sandal on the real head, on the words
    "L19": ([S("0238", 4.66, (0.5, 0.5, 1.0), (0.5, 0.42, 1.16), dust=0.7),
             S("0352", 4.8, (0.47, 0.5, 1.0), (0.47, 0.53, 1.05), dust=0.4,
               overlay=("abhishek", {"mask": "images/masks/0352.png", "head": [0.484, 0.255], "half": 0.128, "chin": 0.617,
                                     "starts": [0.82, 1.28, 1.96, 2.70]})),
             S("0204", 2.1, (0.5, 0.58, 1.08), (0.5, 0.48, 1.2))],
            [B("maroon", ["महामस्तकाभिषेक"], 86, UP, at=0.6, dur=3.6),
             B("tag", ["हर 12 साल"], 52, UP + 160, at=1.2, dur=3.0),
             B("tag", ["दूध"], 56, 1450, x=165, on=1, at=0.82, end_on=2, shine=False),
             B("tag", ["दही"], 56, 1450, x=370, on=1, at=1.28, end_on=2, shine=False),
             B("tag", ["केसर"], 56, 1450, x=595, on=1, at=1.96, end_on=2, shine=False),
             B("tag", ["चंदन"], 56, 1450, x=840, on=1, at=2.70, end_on=2, shine=False)]),
    # a turning globe with arcs from across the world, then the real crowds
    "L20": ([SC("globe", 1.1, dust=0.2),
             S("0312", 1.0, (0.5, 0.62, 1.15), (0.5, 0.52, 1.0))],
            [B("maroon", ["देश-विदेश से लाखों श्रद्धालु"], 62, UP - 60, at=0.6)]),
    "L21": ([S("0111", 1.0, (0.5, 0.4, 1.18), (0.5, 0.46, 1.0), dust=0.9, glow="tr", glow_amt=0.4)],
            [B("maroon", ["क्या आपने भगवान बाहुबली", "के दर्शन किए हैं?"], 62, MID + 300, at=0.2),
             B("tag", ["कमेंट में जरूर बताइए"], 56, MID + 510, at=4.0, hold_to_end=True)]),
    "L22": ([S("0337", 1.0, (0.5, 0.5, 1.12), (0.5, 0.56, 1.0), fade=0.6, dust=0.9, glow="tc", glow_amt=0.3)],
            [B("gold", ["जय जिनेंद्र"], 132, UP + 40, at=-0.1, hold_to_end=True, display=True),
             B("tag", ["जैन धरोहर"], 44, UP + 175, at=0.5, hold_to_end=True)]),
}

FLASHES = {"L04": 0.45, "L14": 0.55, "L18": 0.5}  # warm flash on the turns

if __name__ == "__main__":
    build(__file__, SEQ, flashes=FLASHES)
