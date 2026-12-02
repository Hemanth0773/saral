import sys
sys.path.insert(0, r"D:\MiniProject_CSE7102\backend")

from app.services.translation_service import (
    translation_service as t,
)

EN = (
    "This scholarship is for students who are getting their first PG Degree. "
    "If you already have a postgraduate degree, you cannot apply. "
    "You can apply only if you are already accepted into the first year of a PG degree program at a university, college, or institution. "
    "We will call these \"Institutions.\" "
    "If your program combines different levels (integrated programs), the scholarship will only cover the PG part. "
    "You must be younger than 30 years old on the day you were accepted into the first semester or year of your PG program to apply for these scholarships. "
    "This scholarship is only for students who are in a PG degree program full-time. "
    "If you are studying through online, distance learning, mail, private, or part-time methods, you cannot apply. "
    "The scholarship is only for students in PG degree programs that are approved and lead to specific PG degrees. "
    "The UGC (University Grants Commission) announces which degrees these are. "
    "This means the name and length of your course must follow the UGC's rules from 2014, and any changes made since then."
)

languages = [
    ("en", "English"),
    ("kn", "Kannada"),
    ("hi", "Hindi"),
    ("te", "Telugu"),
    ("ta", "Tamil"),
    ("ml", "Malayalam"),
    ("mr", "Marathi"),
    ("bn", "Bengali"),
    ("gu", "Gujarati"),
    ("pa", "Punjabi"),
    ("or", "Odia"),
    ("ur", "Urdu"),
]

results = []

for code, name in languages:
    print(f"\n{'='*70}")
    print(f"Testing: {name} ({code})")
    print(f"{'='*70}")
    
    try:
        result, metadata = t.translate(EN, "en", code)
        
        errors, warnings = t.validate_translation(EN, result, 0)
        sem_errors, sem_warnings = t.validate_semantics(EN, result, "en", code)
        
        all_errors = errors + sem_errors
        all_warnings = warnings + sem_warnings
        
        gen_ok = True  # If we got here, generation succeeded
        val_ok = len(all_errors) == 0
        
        results.append({
            "lang": code,
            "name": name,
            "generation": gen_ok,
            "validation": val_ok,
            "errors": all_errors,
            "warnings": all_warnings,
            "time_ms": metadata.get("translation_time_ms", 0),
            "output_len": len(result),
        })
        
        print(f"Generation: OK")
        print(f"Validation: {'PASS' if val_ok else 'FAIL'}")
        print(f"Output length: {len(result)} chars")
        print(f"Time: {metadata.get('translation_time_ms', 0)}ms")
        
        if all_errors:
            print(f"ERRORS ({len(all_errors)}):")
            for e in all_errors:
                print(f"  - {e}")
        if all_warnings:
            print(f"WARNINGS ({len(all_warnings)}):")
            for w in all_warnings:
                print(f"  - {w}")
        
        # Show first 200 chars of translation
        print(f"Translation preview: {result[:200]}...")
        
    except Exception as e:
        print(f"GENERATION FAILED: {type(e).__name__}: {e}")
        results.append({
            "lang": code,
            "name": name,
            "generation": False,
            "validation": False,
            "errors": [str(e)],
            "warnings": [],
            "time_ms": 0,
            "output_len": 0,
        })

print(f"\n{'='*70}")
print("SUMMARY")
print(f"{'='*70}")
print(f"{'Lang':<4} {'Name':<12} {'Gen':<6} {'Val':<6} {'Time(ms)':<8} {'OutLen':<7} {'Errors'}")
print(f"{'-'*70}")
for r in results:
    gen = "OK" if r["generation"] else "FAIL"
    val = "PASS" if r["validation"] else "FAIL"
    err_count = len(r["errors"])
    print(f"{r['lang']:<4} {r['name']:<12} {gen:<6} {val:<6} {r['time_ms']:<8} {r['output_len']:<7} {err_count}")
    if r["errors"]:
        for e in r["errors"]:
            print(f"    - {e}")

gen_ok = sum(1 for r in results if r["generation"])
val_ok = sum(1 for r in results if r["validation"])
print(f"\nGeneration OK: {gen_ok}/12")
print(f"Validation PASS: {val_ok}/12")
gen_fail = [r["name"] for r in results if not r["generation"]]
val_fail = [r["name"] for r in results if not r["validation"]]
if gen_fail:
    print(f"Generation FAILED: {gen_fail}")
if val_fail:
    print(f"Validation FAILED: {val_fail}")