"""
Synthetic Telugu-English Civic Grievance Dataset Generator for SmartGrievance AI.
Generates 2,400+ labelled records with is_synthetic=1, group-held-out template IDs,
duplicate clusters, and realistic English / Telugu / Romanized Telugu / code-mixed text.
"""
import csv
import random
from pathlib import Path
from datetime import datetime, timedelta, timezone

BASE_DIR = Path(__file__).resolve().parent.parent
SYNTH_DIR = BASE_DIR / "data" / "synthetic"
PROC_DIR = BASE_DIR / "data" / "processed"
SYNTH_DIR.mkdir(parents=True, exist_ok=True)
PROC_DIR.mkdir(parents=True, exist_ok=True)

random.seed(42)

DISTRICTS = [
    ("Vijayawada", [("Benz Circle", 16.5062, 80.6480), ("Patamata", 16.4950, 80.6650), ("Governorpet", 16.5120, 80.6320)]),
    ("Visakhapatnam", [("MVP Colony", 17.7413, 83.3340), ("Gajuwaka", 17.6904, 83.2100), ("Madhurawada", 17.7920, 83.3560)]),
    ("Guntur", [("Brodipet", 16.3067, 80.4365), ("Arundelpet", 16.3020, 80.4420), ("Lakshmipuram", 16.3110, 80.4280)]),
    ("Tirupati", [("Korlagunta", 13.6288, 79.4192), ("Tiruchanur", 13.6080, 79.4500), ("MR Palli", 13.6210, 79.4110)]),
    ("Hyderabad", [("Madhapur", 17.4486, 78.3908), ("Kukatpally", 17.4948, 78.3996), ("Dilsukhnagar", 17.3688, 78.5247)]),
]

# (department, subcategory, priority_hint, templates_by_lang)
TEMPLATES = [
    # MUNICIPAL
    ("Municipal", "Road damage and potholes", "MEDIUM", {
        "en": [
            ("Large potholes on {area} main road", "There are deep potholes near {area} causing traffic jams and two-wheeler accidents daily."),
            ("Damaged road near {area} junction", "Road surface is completely broken after rain in {area}. Vehicles are getting stuck."),
            ("Broken asphalt and road craters in {area}", "Please repair the damaged road in {area}. School buses face difficulty passing."),
        ],
        "te": [
            ("{area} లో రోడ్డు గుంతలు", "{area} మెయిన్ రోడ్ పై పెద్ద గుంతలు ఉన్నాయి. వాహనాలు వెళ్ళడానికి చాలా ఇబ్బందిగా ఉంది."),
            ("{area} లో రోడ్డు దెబ్బతింది", "వర్షం వల్ల {area} లో రోడ్డు మొత్తం పాడైపోయింది. వెంటనే మరమ్మతులు చేయండి."),
        ],
        "te-en": [
            ("{area} lo road guuntalu ekkuva", "{area} main road meeda pedda potholes unnayi, bike riders padipotunnaru."),
            ("{area} road chala kharab ga undi", "Rain valla {area} lo road mottham damage ayindi, please repair cheyandi."),
        ],
        "mixed": [
            ("{area} road lo deep potholes", "{area} main road chala worst ga undi, daily accidents avtunnayi."),
            ("Road damage in {area} area", "{area} lo road repair cheyandi sir, vehicles ki chala problem."),
        ],
    }),
    ("Municipal", "Garbage collection", "MEDIUM", {
        "en": [
            ("Garbage not collected in {area}", "Municipal garbage truck has not visited {area} for 5 days. Waste is overflowing."),
            ("Overflowing dustbins in {area}", "Bad smell and stray dogs near overflowing garbage bin in {area}."),
        ],
        "te": [
            ("{area} లో చెత్త సేకరణ లేదు", "{area} లో నాలుగు రోజులుగా చెత్త బండి రాలేదు. వీధులన్నీ దుర్వాసన వస్తున్నాయి."),
        ],
        "te-en": [
            ("{area} lo chetta bandi raledu", "{area} lo 4 days nundi garbage collect cheyaledu, bad smell vastundi."),
        ],
        "mixed": [
            ("Garbage overflow in {area}", "{area} lo dustbins full ayipoyayi, municipal staff ravatledu."),
        ],
    }),
    ("Municipal", "Streetlights", "MEDIUM", {
        "en": [
            ("Streetlights not working in {area}", "All streetlights on {area} 3rd lane are off for a week, making it unsafe at night."),
            ("Broken streetlight pole in {area}", "Streetlight near {area} park is flickering and completely dark after 7 PM."),
        ],
        "te": [
            ("{area} లో వీధి దీపాలు వెలగడం లేదు", "{area} వీధిలో లైట్లు పనిచేయడం లేదు. రాత్రిపూట చీకటిగా ఉండి భయంగా ఉంది."),
        ],
        "te-en": [
            ("{area} lo street lights pani cheyatledu", "{area} lo night time mottam dark ga undi, lights repair cheyandi."),
        ],
        "mixed": [
            ("Streetlights off in {area}", "{area} road lo streetlights levu, night walk cheyadam kastam ga undi."),
        ],
    }),
    ("Municipal", "Drainage problems", "MEDIUM", {
        "en": [
            ("Blocked drainage overflowing in {area}", "Sewage water is overflowing onto the street in {area} due to a clogged drain."),
            ("Open manhole and drainage leak in {area}", "Drainage cover is broken in {area} and dirty water is stagnating."),
        ],
        "te": [
            ("{area} లో డ్రైనేజీ పొంగిపొర్లుతోంది", "{area} లో మురుగునీరు రోడ్డుపైకి వస్తోంది. దోమలు ఎక్కువయ్యాయి."),
        ],
        "te-en": [
            ("{area} lo drainage overflow avtundi", "{area} street lo sewage water bayataki vastundi, chala smell."),
        ],
        "mixed": [
            ("Drainage block in {area}", "{area} lo drainage clean cheyandi, dirty water road meeda undi."),
        ],
    }),

    # WATER
    ("Water", "Water leakage", "MEDIUM", {
        "en": [
            ("Main water pipeline leaking in {area}", "Drinking water is wasting continuously from a burst pipe near {area}."),
            ("Underground water pipe leak in {area}", "Clean water is leaking onto the road in {area} since yesterday morning."),
        ],
        "te": [
            ("{area} లో నీటి పైపు లీకేజీ", "{area} లో త్రాగునీటి పైపు పగిలి నీరు వృధా అవుతోంది."),
        ],
        "te-en": [
            ("{area} lo water pipe leakage", "{area} lo drinking water pipe break ayi water waste avtundi."),
        ],
        "mixed": [
            ("Water pipe leak in {area}", "{area} lo main pipeline leak avtundi, please fix immediately."),
        ],
    }),
    ("Water", "Water shortage", "MEDIUM", {
        "en": [
            ("No water supply in {area} for 3 days", "Municipal tap water has not come to {area} for three days. Residents are suffering."),
            ("Low water pressure in {area}", "Water supply in {area} lasts only 10 minutes with very low pressure."),
        ],
        "te": [
            ("{area} లో నీటి కొరత", "{area} లో మూడు రోజులుగా మంచినీరు రావడం లేదు. దయచేసి నీరు విడుదల చేయండి."),
        ],
        "te-en": [
            ("{area} lo water supply ledu", "{area} lo 3 days nundi tap water raledu, chala ibbandi ga undi."),
        ],
        "mixed": [
            ("Water shortage in {area}", "{area} lo municipal water ravatledu, tanker pampinchandi."),
        ],
    }),
    ("Water", "Contaminated water", "HIGH", {
        "en": [
            ("Contaminated muddy tap water in {area}", "Tap water in {area} isyellow, foul-smelling, and causing stomach illness in children."),
            ("Sewage mixing with drinking water in {area}", "Drinking water smells like sewage in {area}. People are falling sick with fever."),
        ],
        "te": [
            ("{area} లో కలుషిత నీరు", "{area} లో నల్లా నీరు మురికిగా, దుర్వాసనతో వస్తోంది. పిల్లలకు జ్వరం, వాంతులు వస్తున్నాయి."),
        ],
        "te-en": [
            ("{area} lo contaminated water vastundi", "{area} lo tap water dirty ga undi, kids ki stomach pain vastundi."),
        ],
        "mixed": [
            ("Dirty contaminated water in {area}", "{area} lo drinking water lo drainage mix ayindi, people sick avtunnaru."),
        ],
    }),

    # ELECTRICITY
    ("Electricity", "Power cuts", "MEDIUM", {
        "en": [
            ("Frequent power cuts in {area}", "Unscheduled power cuts happening 5 times a day in {area}."),
            ("No electricity in {area} since morning", "Power outage in {area} for the last 6 hours without any notice."),
        ],
        "te": [
            ("{area} లో తరచుగా విద్యుత్ కోత", "{area} లో రోజుకు ఐదు సార్లు కరెంట్ పోతోంది. చాలా ఇబ్బందిగా ఉంది."),
        ],
        "te-en": [
            ("{area} lo current ledu", "{area} lo morning nundi power cut undi, eppudu vastundo teliyatledu."),
        ],
        "mixed": [
            ("Frequent power cuts in {area}", "{area} lo daily current potundi, voltage fluctuation kuda undi."),
        ],
    }),
    ("Electricity", "Electrical hazards", "HIGH", {
        "en": [
            ("Live electric wire snapped on road in {area}", "High voltage live wire fell near {area} school gate. Huge danger of electrocution!"),
            ("Sparks and fire from electric box in {area}", "Junction box in {area} is sparking heavily and smoke is coming out."),
        ],
        "te": [
            ("{area} లో తెగిపడిన కరెంట్ తీగ", "{area} రోడ్డుపై లైవ్ కరెంట్ తీగ తెగిపడింది. ప్రాణాలకు ప్రమాదం ఉంది, వెంటనే స్పందించండి."),
        ],
        "te-en": [
            ("{area} lo live current wire padindi", "{area} school pakkana electric wire spark avtundi, chala danger ga undi!"),
        ],
        "mixed": [
            ("Live wire hazard in {area}", "{area} lo electric pole nundi sparks vastunnayi, emergency ga current off cheyandi."),
        ],
    }),
    ("Electricity", "Damaged poles and transformers", "HIGH", {
        "en": [
            ("Leaning electric pole about to fall in {area}", "Electric pole in {area} is tilted dangerously after storm and may collapse."),
            ("Transformer leaking oil and sparking in {area}", "Distribution transformer in {area} is making loud noise and leaking oil."),
        ],
        "te": [
            ("{area} లో వంగిన కరెంట్ స్తంభం", "{area} లో కరెంట్ స్తంభం పడిపోయే స్థితిలో ఉంది. వెంటనే మార్చండి."),
        ],
        "te-en": [
            ("{area} lo transformer blast ayye la undi", "{area} lo electric pole tilt ayindi, eppudaina padipovachu."),
        ],
        "mixed": [
            ("Damaged transformer in {area}", "{area} lo transformer nundi smoke vastundi, immediate repair kavali."),
        ],
    }),

    # HEALTH
    ("Health", "Public health hazards", "HIGH", {
        "en": [
            ("Dengue mosquito breeding and stagnant water in {area}", "Several dengue cases reported in {area} due to stagnant sewage and lack of fogging."),
            ("Dead animal carcass causing health hazard in {area}", "Dead animal lying near {area} market for 2 days, spreading foul smell and disease risk."),
        ],
        "te": [
            ("{area} లో డెంగ్యూ దోమల బెడద", "{area} లో దోమలు విపరీతంగా ఉన్నాయి. ఫాగింగ్ చేయించండి, జ్వరాలు వస్తున్నాయి."),
        ],
        "te-en": [
            ("{area} lo dengue cases ekkuva ayyayi", "{area} lo mosquitoes chala unnayi, fogging cheyinchandi please."),
        ],
        "mixed": [
            ("Health hazard in {area}", "{area} lo stagnant water valla dengue fever vastundi, immediate fogging kavali."),
        ],
    }),
    ("Health", "Sanitation risks", "MEDIUM", {
        "en": [
            ("Public toilet unhygienic in {area}", "Public restroom near {area} bus stop is filthy and has no water."),
            ("Medical waste dumped near {area}", "Clinic waste and syringes dumped in open plot in {area}."),
        ],
        "te": [
            ("{area} లో పారిశుధ్య లోపం", "{area} బస్ స్టాప్ దగ్గర పబ్లిక్ టాయిలెట్ చాలా అపరిశుభ్రంగా ఉంది."),
        ],
        "te-en": [
            ("{area} lo sanitation chala worst", "{area} hospital pakkana medical waste padesaru."),
        ],
        "mixed": [
            ("Sanitation issue in {area}", "{area} public toilet clean ga ledu, health risk undi."),
        ],
    }),

    # POLICE
    ("Police", "Public safety emergencies", "HIGH", {
        "en": [
            ("Violent fight and threat to public safety in {area}", "Group of armed men fighting near {area} market. Immediate police patrol needed!"),
            ("Gas leak and fire emergency near {area}", "Strong gas leak smell and fire risk reported at {area} commercial complex."),
        ],
        "te": [
            ("{area} లో అత్యవసర భద్రతా సమస్య", "{area} మార్కెట్ దగ్గర గొడవ జరుగుతోంది. వెంటనే పోలీసులను పంపండి."),
        ],
        "te-en": [
            ("{area} lo emergency police help kavali", "{area} lo pedda godava jarugutundi, immediate ga police patrol pampandi."),
        ],
        "mixed": [
            ("Emergency safety issue in {area}", "{area} lo fire and gas leak risk undi, please send police and fire team."),
        ],
    }),
    ("Police", "Suspicious activities", "HIGH", {
        "en": [
            ("Suspicious persons loitering near {area} ATM at night", "Unknown people tampering with parked bikes and loitering near {area} ATM."),
        ],
        "te": [
            ("{area} లో అనుమానాస్పద వ్యక్తులు", "{area} ఏటీఎం దగ్గర రాత్రిపూట అనుమానాస్పద వ్యక్తులు తిరుగుతున్నారు."),
        ],
        "te-en": [
            ("{area} lo suspicious persons tirugutunnaru", "{area} night time lo unknown gang bikes daggaraki vastunnaru."),
        ],
        "mixed": [
            ("Suspicious activity in {area}", "{area} lo night patrol penchandi, theft fear undi."),
        ],
    }),
    ("Police", "Harassment", "HIGH", {
        "en": [
            ("Eve teasing and harassment near {area} college", "Students facing harassment near {area} bus stop every evening. Need police picket."),
        ],
        "te": [
            ("{area} లో వేధింపులు", "{area} కాలేజీ దగ్గర విద్యార్థినులను కొందరు వేధిస్తున్నారు. చర్యలు తీసుకోండి."),
        ],
        "te-en": [
            ("{area} lo harassment ekkuva ayindi", "{area} bus stop daggara evening time lo eve teasing jarugutundi."),
        ],
        "mixed": [
            ("Harassment near {area}", "{area} college road lo police patrolling pettandi."),
        ],
    }),
    ("Police", "Traffic nuisance", "MEDIUM", {
        "en": [
            ("Illegal parking blocking {area} road", "Auto rickshaws and trucks parked illegally on {area} road causing severe traffic jam."),
        ],
        "te": [
            ("{area} లో ట్రాఫిక్ సమస్య", "{area} రోడ్డుపై అక్రమ పార్కింగ్ వల్ల ట్రాఫిక్ జామ్ అవుతోంది."),
        ],
        "te-en": [
            ("{area} lo traffic jam ekkuva", "{area} lo wrong side driving and illegal parking valla traffic block."),
        ],
        "mixed": [
            ("Traffic nuisance in {area}", "{area} junction lo traffic police ledu, daily jam avtundi."),
        ],
    }),

    # OTHER
    ("Other", "Manual triage", "LOW", {
        "en": [
            ("General inquiry about municipal certificate in {area}", "Need information on where to apply for residence certificate in {area}."),
        ],
        "te": [
            ("{area} లో సాధారణ విచారణ", "{area} కార్యాలయం పనివేళలు తెలియజేయగలరు."),
        ],
        "te-en": [
            ("{area} office timings teliyadu", "{area} lo certificate kosam ekkada apply cheyali?"),
        ],
        "mixed": [
            ("General request for {area}", "{area} municipal office contact number kavali."),
        ],
    }),
]

TYPOS = [
    ("road", "roadd"), ("water", "watre"), ("please", "pls"), ("immediately", "immidiately"),
    ("garbage", "garbge"), ("electricity", "electricty"), ("street", "stret"), ("problem", "problm"),
]


def add_noise(text: str) -> str:
    if random.random() < 0.25:
        src, dst = random.choice(TYPOS)
        if src in text.lower():
            text = text.replace(src, dst, 1)
    return text


def main():
    records = []
    now = datetime.now(timezone.utc)
    cluster_counter = 1
    rec_id = 1

    # Generate ~2,400 records
    for _ in range(2400):
        dept, subcat, prio, lang_map = random.choice(TEMPLATES)
        lang = random.choices(["en", "te", "te-en", "mixed"], weights=[0.35, 0.20, 0.25, 0.20])[0]
        if lang not in lang_map:
            lang = "en"
        tpl_idx = random.randrange(len(lang_map[lang]))
        title_tpl, desc_tpl = lang_map[lang][tpl_idx]
        template_group_id = f"{dept}_{subcat}_{lang}_{tpl_idx}".replace(" ", "_")

        district, areas = random.choice(DISTRICTS)
        area, lat, lon = random.choice(areas)
        # Small jitter for synthetic coordinates
        lat_j = round(lat + random.uniform(-0.008, 0.008), 6)
        lon_j = round(lon + random.uniform(-0.008, 0.008), 6)

        title = add_noise(title_tpl.format(area=area))
        desc = add_noise(desc_tpl.format(area=area))

        # Assign duplicate cluster IDs for ~25% of records (same dept + subcat + area)
        dup_cluster = f"DUP-{dept[:3].upper()}-{area[:3].upper()}-{random.randint(1, 3)}" if random.random() < 0.25 else ""
        created_at = (now - timedelta(days=random.randint(0, 14), hours=random.randint(0, 23))).isoformat()

        records.append({
            "id": rec_id,
            "title": title,
            "description": desc,
            "department": dept,
            "subcategory": subcat,
            "priority": prio,
            "language": lang,
            "district": district,
            "area": area,
            "latitude": lat_j,
            "longitude": lon_j,
            "template_group_id": template_group_id,
            "duplicate_cluster_id": dup_cluster,
            "created_at": created_at,
            "is_synthetic": 1,
        })
        rec_id += 1

    fieldnames = list(records[0].keys())
    for out_path in [SYNTH_DIR / "synthetic_grievances.csv", PROC_DIR / "grievances_clean.csv"]:
        with open(out_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(records)

    print(f"Generated {len(records)} synthetic records (is_synthetic=1).")
    print(f"Saved to {SYNTH_DIR / 'synthetic_grievances.csv'} and {PROC_DIR / 'grievances_clean.csv'}")


if __name__ == "__main__":
    main()
