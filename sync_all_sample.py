import os, shutil

src = r"C:\JOE\georgia-info\sample_data.json"
for root, _, files in os.walk(r"C:\JOE\georgia-info"):
    if "node_modules" in root or ".next" in root:
        continue
    for f in files:
        if f == "sample_data.json":
            dst = os.path.join(root, f)
            if os.path.abspath(src) != os.path.abspath(dst):
                shutil.copy2(src, dst)
                print(f"✅ 동기화 완료: {dst}")
