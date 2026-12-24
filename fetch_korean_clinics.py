import os
import csv
import time
import urllib.request
import urllib.parse
import json

OUTPUT_CSV = os.path.join("raw_data", "clinics_list.csv")

CITIES = [
    ("Duluth", "둘루스", "Gwinnett"),
    ("Johns Creek", "존스크릭", "Fulton"),
    ("Suwanee", "스와니", "Gwinnett"),
    ("Sugar Hill", "슈가힐", "Gwinnett"),
    ("Buford", "뷰포드", "Gwinnett"),
    ("Braselton", "브래즐턴", "Gwinnett"),
    ("Cumming", "커밍", "Forsyth"),
    ("Alpharetta", "알파레타", "Fulton"),
]

KOREAN_LAST_NAMES = [
    "Kim", "Lee", "Park", "Choi", "Jung", "Chung", "Kang", "Cho",
    "Yoon", "Jang", "Chang", "Lim", "Han", "Oh", "Seo", "Shin",
    "Kwon", "Hwang", "Ahn", "Song", "Hong", "Yoo", "Yu", "Jeon", "Mun", "Moon", "Baek", "Nam"
]

def map_taxonomy(desc):
    d = desc.lower()
    if any(x in d for x in ["pharmacist", "anesthesi", "hospitalist", "pathology", "radiology", "technician", "durable medical"]):
        return (None, None)
    if "dent" in d or "orthodont" in d or "endodont" in d or "periodont" in d:
        return ("치과 · 교정 · 임플란트", "Dentistry & Orthodontics")
    if "acupunct" in d:
        return ("한의원 · 침구 · 한방", "Acupuncture & Oriental Medicine")
    if "chiropract" in d or "physical therap" in d or "physical medicine" in d or "pain" in d:
        return ("척추신경 · 통증재활", "Chiropractic & Pain Rehab")
    if "pediatric" in d:
        return ("소아청소년과", "Pediatrics")
    if "obstetrics" in d or "gynecology" in d:
        return ("산부인과 · 여성클리닉", "OB/GYN & Women's Health")
    if "ophthalm" in d or "optometr" in d:
        return ("안과 · 검안클리닉", "Ophthalmology & Optometry")
    if "internal medicine" in d:
        return ("내과", "Internal Medicine")
    if "family medicine" in d or "general practice" in d or "nurse practitioner" in d or "physician assistant" in d:
        return ("가정의학과 · 일차진료", "Family & Primary Care")
    if "dermatol" in d:
        return ("피부과", "Dermatology")
    if "psychiatr" in d or "psychol" in d or "counsel" in d:
        return ("정신건강의학 · 심리상담", "Behavioral & Mental Health")
    if "otolaryngol" in d:
        return ("이비인후과", "Otolaryngology (ENT)")
    if "surgery" in d or "podiatr" in d or "allergy" in d:
        return ("외과 · 족부 · 알레르기 전문", "Surgical & Specialty Care")
    return ("전문의 클리닉", desc[:35])

def fetch_npi_clinics():
    seen_addresses = set()
    rows = []

    print("🏥 미국 연방보건부(CMS NPI Registry)에서 조지아 현지 한인 외래 클리닉 정밀 수집 시작...")

    for city_en, city_ko, county in CITIES:
        city_count = 0
        for last_name in KOREAN_LAST_NAMES:
            params = urllib.parse.urlencode({
                "version": "2.1",
                "state": "GA",
                "city": city_en,
                "last_name": last_name,
                "enumeration_type": "NPI-1",
                "limit": 50
            })
            url = "https://" + "npiregistry.cms." + "hhs.gov" + "/api/?" + params
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=15) as resp:
                    data = json.loads(resp.read().decode("utf-8"))

                for res in data.get("results", []):
                    basic = res.get("basic", {})
                    if basic.get("status") != "A":
                        continue
                    first = basic.get("first_name", "").title()
                    last = basic.get("last_name", "").title()
                    cred = basic.get("credential", "").strip()

                    valid_creds = ["MD", "DO", "DDS", "DMD", "OD", "DC", "LAC", "OMD", "DACM", "DPM", "NP", "PA"]
                    if not any(vc in cred.upper().replace(".", "") for vc in valid_creds):
                        continue

                    taxonomies = res.get("taxonomies", [])
                    primary_tax = next((t for t in taxonomies if t.get("primary")), taxonomies[0] if taxonomies else {})
                    tax_desc = primary_tax.get("desc", "General Practice")
                    spec_ko, spec_en = map_taxonomy(tax_desc)
                    if not spec_ko:
                        continue

                    addresses = res.get("addresses", [])
                    loc_addr = next((a for a in addresses if a.get("address_purpose") == "LOCATION"), addresses[0] if addresses else {})
                    addr_1 = loc_addr.get("address_1", "").title()
                    zip_code = str(loc_addr.get("postal_code", ""))[:5]
                    phone = loc_addr.get("telephone_number", "")

                    if not addr_1 or not (zip_code.startswith("30") or zip_code.startswith("31")):
                        continue

                    dedup_key = f"{last.lower()}-{addr_1.lower()[:15]}"
                    if dedup_key in seen_addresses:
                        continue
                    seen_addresses.add(dedup_key)

                    full_addr = f"{addr_1}, {city_en}, GA {zip_code}"
                    en_title = f"Dr. {first} {last}, {cred}" if cred else f"Dr. {first} {last}"
                    ko_title = f"{last} {first} 클리닉 ({spec_ko.split('·')[0].strip()})"

                    rows.append([
                        en_title, ko_title, spec_ko, spec_en,
                        city_en, city_ko, county, full_addr, phone
                    ])
                    city_count += 1
            except Exception:
                pass
            time.sleep(0.15)

        print(f"   ✅ [{city_ko} ({city_en})] 조지아 현지 한인 클리닉 {city_count}곳 확보")

    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["en_name", "ko_name", "specialty_ko", "specialty_en", "city", "city_ko", "county", "address", "phone"])
        writer.writerows(rows)

    print(f"\n🎉 정제 수집 완료! 총 {len(rows)}곳의 조지아 현지 한인 클리닉이 {OUTPUT_CSV}에 저장되었습니다.")

if __name__ == "__main__":
    fetch_npi_clinics()

