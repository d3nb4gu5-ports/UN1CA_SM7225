          python3 - <<'PY'
          import re
          from pathlib import Path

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
                      r'^([ \t]*)((?:APPLY_PATCH|SMALI_PATCH|DOWNLOAD_FILE)(?:[^\n]*\\\n)*[^\n]*)$',
                      r'\1\2 || echo "::warning::Patch dilewati (tidak cocok): ' + cp.parent.name + r'"',
                      ct,
                      flags=re.MULTILINE,
                  )
                  if cnt:
                      cp.write_text(ct_new)
          PY
