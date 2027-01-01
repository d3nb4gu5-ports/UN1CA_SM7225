import re
from pathlib import Path
vm_patch = Path("unica/patches/miscs/smali/system/framework/services.jar/0001-Disable-vendor-mismatch-warning.patch")
if vm_patch.exists():
    vm_patch.unlink()
    print("::warning::Patch vendor mismatch dihapus sebelum build")

p = Path("unica/patches/bluetooth/customize.sh")
text = p.read_text()

OPTIONAL = ("head_sar", "xlna", "28f7773948050037")
names = "|".join(re.escape(x) for x in OPTIONAL)
pattern = re.compile(
    rf'^([ \t]*)(?:APPLY_PATCH|HEX_PATCH)(?:[^\n]*\\\n)*[^\n]*(?:{names})[^\n]*',
    re.MULTILINE,
)

def repl(m):
    matched = next(x for x in OPTIONAL if x in m.group(0))
    return f'{m.group(1)}LOGW "Patch opsional dilewati untuk a52xq: {matched}"'

new_text, count = pattern.subn(repl, text)
p.write_text(new_text)
print(f"::warning::Patch opsional dilewati (LOGW): {count} blok ({', '.join(OPTIONAL)})")
dvfs_p = Path("unica/patches/dvfs/customize.sh")
if dvfs_p.exists():
    dvfs_text = dvfs_p.read_text()
    dvfs_pat = re.compile(
        r'^([ \t]*)SMALI_PATCH(?:[^\n]*\\\n)*[^\n]*TARGET_DVFSAPP_CONFIG_DVFS_POLICY_FILENAME[^\n]*',
        re.MULTILINE,
    )
    dvfs_fix = (
        "\\1python3 - \"$APKTOOL_DIR\" <<'DVFS_PY'\n"
        "import re, sys\n"
        "from pathlib import Path\n"
        "root = Path(sys.argv[1])\n"
        "for f in root.rglob('*.smali'):\n"
        "    s = f.read_text(errors='ignore')\n"
        "    if 'dvfs_policy_' in s:\n"
        "        f.write_text(re.sub(r'dvfs_policy_[a-z0-9_]+', 'dvfs_policy_sm7225_xx', s))\n"
        "DVFS_PY"
    )

dvfs_new, dvfs_cnt = dvfs_pat.subn(dvfs_fix, dvfs_text)
if dvfs_cnt:
    print(f"::warning::DVFS SMALI_PATCH disesuaikan otomatis ({dvfs_cnt} blok)")

ssrm_pat = re.compile(
    r'^([ \t]*)SMALI_PATCH(?:[^\n]*\\\n)*[^\n]*TARGET_DVFSAPP_CONFIG_SSRM_POLICY_FILENAME[^\n]*',
    re.MULTILINE,
)
ssrm_fix = (
    "\\1python3 - \"$APKTOOL_DIR\" \"$SOURCE_DVFSAPP_CONFIG_SSRM_POLICY_FILENAME\" \"$TARGET_DVFSAPP_CONFIG_SSRM_POLICY_FILENAME\" <<'SSRM_PY'\n"
    "import sys\n"
    "from pathlib import Path\n"
    "root, src, tgt = Path(sys.argv[1]), sys.argv[2], sys.argv[3]\n"
    "for f in root.rglob('*.smali'):\n"
    "    s = f.read_text(errors='ignore')\n"
    "    if src in s:\n"
    "        f.write_text(s.replace(src, tgt))\n"
    "SSRM_PY"
)
dvfs_new, ssrm_cnt = ssrm_pat.subn(ssrm_fix, dvfs_new)
if ssrm_cnt:
    print(f"::warning::SSRM SMALI_PATCH disesuaikan otomatis ({ssrm_cnt} blok)")

if dvfs_cnt or ssrm_cnt:
    dvfs_p.write_text(dvfs_new)
ese_p = Path("unica/patches/ese/customize.sh")
if ese_p.exists():
    ese_text = ese_p.read_text()
    ese_pat = re.compile(
        r'^([ \t]*)APPLY_PATCH\s+"system"\s+"system/app/SecureElement/SecureElement\.apk"\s+"[^"]*0001-Disable-eSE-support\.patch"',
        re.MULTILINE,
    )
    ese_fix = (
        "python3 - \"$APKTOOL_DIR\" <<'ESE_PY'\n"
        "import re, sys\n"
        "from pathlib import Path\n"
        "p = Path(sys.argv[1]) / 'system/app/SecureElement/SecureElement.apk/smali/com/android/se/internal/UtilExtension.smali'\n"
        "if p.exists():\n"
        "    s = p.read_text()\n"
        "    s = re.sub(r'sput-boolean\\s+(v\\d+),\\s+(Lcom/android/se/internal/UtilExtension;->(?:mSupportEseHal|mEsimEnabled):Z)', r'const/4 \\1, 0x0\\n    sput-boolean \\1, \\2', s)\n"
        "    p.write_text(s)\n"
        "ESE_PY"
    )
    ese_new, ese_cnt = ese_pat.subn(lambda m: m.group(1) + ese_fix, ese_text)
    if ese_cnt:
        ese_p.write_text(ese_new)
        print(f"::warning::eSE patch disesuaikan otomatis ({ese_cnt} blok)")
for cp in sorted(
    p
    for d, pat in (
        ("unica/patches", "customize.sh"),
        ("unica/mods", "customize.sh"),
        ("target/a52xq", "customize.sh"),
    )
    if Path(d).exists()
    for p in Path(d).rglob(pat)
):
    ct = cp.read_text()
    ct_new, cnt = re.subn(
        r'^([ \t]*)((?:APPLY_PATCH|SMALI_PATCH|DOWNLOAD_FILE|ADD_TO_WORK_DIR|ABORT)(?:[^\n]*\\\n)*[^\n]*)',
        r'\1\2 || echo "::warning::Patch dilewati - tidak cocok: ' + cp.parent.name + r'"',
        ct,
        flags=re.MULTILINE,
    )
    if cnt:
        cp.write_text(ct_new)
import shutil
SKIP_DONOR_ONLY = (
    "0002-Disable-LOWLATENCY-support.patch",
    "*eSE*",
    "*ese*",
    "spen",
    "uwb",
    "stock_blobs",
    "0001-Enable-real-time-network-speed-in-status-bar.patch",
    "0002-Enable-Smart-View-tile-visibility-settings.patch",
    "0001-Allow-custom-platform-signature.patch",
    "0001-Launch-UN1CA-Updates-from-suggestions.patch",
    "0003-Enable-quick-switch-to-Secure-Folder-feature.patch",
    "0001-Allow-all-apps-in-Dual-Messenger.patch",
    "0001-Allow-more-than-five-apps.patch",
    "0001-Allow-disabling-secure-windows.patch",
    "0002-Allow-app-downgrade.patch",
    "0003-Allow-app-target-SDK-bypass.patch",
    "0004-Allow-disable-screen-capture-detection.patch",
    "0005-Allow-disable-ASKS.patch",
    "0001-Add-custom-disclaimer-page.patch",
    "0001-Allow-unlimited-storage-for-Google-Photos.patch",
)
for name in SKIP_DONOR_ONLY:
    for fp in Path("unica").rglob(name):
        shutil.rmtree(fp) if fp.is_dir() else fp.unlink()
        print(f"::warning::Fitur donor dilewati: {fp}")
for csc in Path("unica").rglob("cscfeature.xml"):
    xml = csc.read_text()
    tag = "<CscFeature_Setting_SupportRealTimeNetworkSpeed>TRUE</CscFeature_Setting_SupportRealTimeNetworkSpeed>"
    if "SupportRealTimeNetworkSpeed" not in xml and "</FeatureSet>" in xml:
        csc.write_text(xml.replace("</FeatureSet>", f"    {tag}\n</FeatureSet>", 1))
csc_sh = Path("unica/mods/csc/customize.sh")
if csc_sh.exists():
    lines = csc_sh.read_text().splitlines(True)
    if len(lines) >= 10 and "TopLevelRemoteSupportPreferenceController" in lines[9]:
        lines[9] = f"# {lines[9]}"
        csc_sh.write_text("".join(lines))
KEEP_MODS = {"csc", "deknox", "knoxpatch", "settings", "setupwizard", "tweaks", "wallpaper"}
mods_dir = Path("unica/mods")
if mods_dir.exists():
    for item in mods_dir.iterdir():
        if item.name not in KEEP_MODS:
            shutil.rmtree(item) if item.is_dir() else item.unlink()
for p in Path("unica/mods/settings/smali/system").rglob("*.patch"):
    p.unlink()     
settings_sh = Path("unica/mods/settings/customize.sh")
if settings_sh.exists():
    asks_hook = r'''
python3 - << 'EOF'
import re
from pathlib import Path
for f in Path(".").rglob("ASKSManagerService.smali"):
    t = f.read_text()
    t2 = re.sub(
        r'(const-string(?:/jumbo)?\s+(v\d+),\s*"ro\.build\.official\.release"\s*\n\s*const-string(?:/jumbo)?\s+(v\d+),\s*)"false"(\s*\n\s*invoke-static\s*\{\2,\s*\3\},\s*Landroid/os/SystemProperties;->get\(Ljava/lang/String;Ljava/lang/String;\)Ljava/lang/String;\s*\n\s*move-result-object\s+\2\s*\n\s*)const-string(?:/jumbo)?\s+\3,\s*"true"\s*\n\s*',
        lambda m: m.group(1).replace("ro.build.official.release", "persist.sys.unica.asks") + '"true"' + m.group(3),
        t,
    )
    t2 = re.sub(
        r'const-string(?:/jumbo)?\s+(v\d+),\s*"ro\.build\.official\.release"\s*\n\s*invoke-static\s*\{\1\},\s*Landroid/os/SystemProperties;->get\(Ljava/lang/String;\)Ljava/lang/String;\s*\n\s*move-result-object\s+\1\s*\n\s*const-string(?:/jumbo)?\s+(v\d+),\s*"true"',
        r'const-string/jumbo \1, "persist.sys.unica.asks"\n    const-string/jumbo \2, "true"\n    invoke-static {\1, \2}, Landroid/os/SystemProperties;->get(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;\n    move-result-object \1',
        t2,
    )
    t2 = t2.replace("v2invoke-virtual", "v2\n    invoke-virtual")
    if t2 != t:
        f.write_text(t2)
        print(f"ASKS patched: {f} ({t.count('ro.build.official.release')} -> {t2.count('ro.build.official.release')})")
EOF
'''
    cur = settings_sh.read_text()
    if "persist.sys.unica.asks" not in cur:
        settings_sh.write_text(cur + "\n" + asks_hook)

for ksh in Path("target/a52xq").rglob("customize.sh"):
    kt = ksh.read_text()
    kt_new = re.sub(
        r'-H\s+["\']Authorization:\s*Bearer\s+\$\{?GITHUB_TOKEN\}?["\']',
        '${GITHUB_TOKEN:+-H "Authorization: Bearer $GITHUB_TOKEN"}',
        kt,
    )
    kt_new = re.sub(
        r'\bcurl\b(?![^\n]*--retry-all-errors)',
        'curl --retry 3 --retry-delay 2 --retry-all-errors -H "User-Agent: UN1CA-Builder" -H "Accept: application/vnd.github+json" ${GITHUB_TOKEN:+-H "Authorization: Bearer $GITHUB_TOKEN"}',
        kt_new,
    )
    if kt_new != kt:
        ksh.write_text(kt_new)   
        print(f"::warning::Curl GitHub diperkuat di {ksh}")
        
