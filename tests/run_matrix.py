"""Run every test on several Blender versions and write tests/TEST_REPORT.md.

    python tests/run_matrix.py <zip> <blender.exe> [<blender.exe> ...]

For every Blender: background integration tests, ZIP install test and the
windowed GUI test. Every run uses its own temporary BLENDER_USER_RESOURCES,
so the real Blender configuration is never touched.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ZIP = os.path.abspath(sys.argv[1])
BLENDERS = [os.path.abspath(p) for p in sys.argv[2:]]
OUT = os.path.join(tempfile.gettempdir(), "amm_matrix")
SHOTS_KEEP = os.path.join(ROOT, "_test_shots")


def run(cmd, env_dir, timeout, log_path):
    env = dict(os.environ, BLENDER_USER_RESOURCES=env_dir)
    t0 = time.time()
    with open(log_path, "w", encoding="utf-8", errors="replace") as log:
        try:
            proc = subprocess.run(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=timeout)
            code = proc.returncode
        except subprocess.TimeoutExpired:
            code = "timeout"
    with open(log_path, encoding="utf-8", errors="replace") as fh:
        return code, fh.read(), time.time() - t0


def version_of(exe):
    out = subprocess.run([exe, "-b", "--factory-startup", "--version"], capture_output=True, text=True,
                         timeout=120).stdout
    m = re.search(r"Blender (\d+\.\d+\.\d+)", out)
    return m.group(1) if m else os.path.basename(os.path.dirname(exe))


def fresh(path):
    shutil.rmtree(path, ignore_errors=True)
    os.makedirs(path)
    return path


def ui_problems(text):
    """Python errors and broken UI references Blender only prints (no exception)."""
    patterns = (r"Traceback \(most recent call last\)", r"rna_uiItemR: property not found",
                r"rna_uiItemO: unknown operator", r"unknown operator '?amm", r"Error: Python")
    found = []
    for line in text.splitlines():
        if any(re.search(p, line) for p in patterns):
            found.append(line.strip())
    return found


def background(exe, ver):
    base = os.path.join(OUT, ver)
    code, text, secs = run([exe, "-b", "--factory-startup", "--python", os.path.join(HERE, "run_tests.py"),
                            "--", ROOT, fresh(os.path.join(base, "work"))],
                           fresh(os.path.join(base, "ur_bg")), 1800, os.path.join(base, "background.log"))
    m = re.search(r"RESULT: (\d+)/(\d+) passed", text)
    fails = re.findall(r"^  FAILED: (.*)$", text, re.M)
    perf = re.search(r"full rebuild .*", text)
    return dict(passed=int(m.group(1)) if m else 0, total=int(m.group(2)) if m else 0, fails=fails,
                crashed=m is None, secs=secs, perf=perf.group(0) if perf else "",
                problems=[p for p in ui_problems(text) if "RuntimeError: Error:" not in p])


def zip_install(exe, ver):
    base = os.path.join(OUT, ver)
    ur = fresh(os.path.join(base, "ur_zip"))
    code1, text1, _ = run([exe, "--factory-startup", "--command", "extension", "install-file", "-r", "user_default",
                           "-e", ZIP], ur, 600, os.path.join(base, "zip_install.log"))
    code2, text2, _ = run([exe, "-b", "--factory-startup", "--python", os.path.join(HERE, "zip_install_check.py")],
                          ur, 600, os.path.join(base, "zip_check.log"))
    checks = re.findall(r"^ZIP (PASS|FAIL) (.*)$", text2, re.M)
    return dict(install_ok=code1 == 0, ok="ZIP RESULT: OK" in text2, checks=checks,
                install_log=text1.strip().splitlines()[-3:])


def gui(exe, ver):
    base = os.path.join(OUT, ver)
    out = fresh(os.path.join(base, "gui"))
    code, text, secs = run([exe, "--factory-startup", "--enable-event-simulate", "--python",
                            os.path.join(HERE, "ui_full.py"), "--", ROOT, out],
                           fresh(os.path.join(base, "ur_gui")), 1800, os.path.join(base, "gui.log"))
    result = os.path.join(out, "ui_result.json")
    checks = json.load(open(result, encoding="utf-8"))["checks"] if os.path.isfile(result) else []
    keep = os.path.join(SHOTS_KEEP, ver)
    shutil.rmtree(keep, ignore_errors=True)
    if os.path.isdir(os.path.join(out, "shots")):
        shutil.copytree(os.path.join(out, "shots"), keep)
    return dict(passed=sum(1 for c in checks if c[1]), total=len(checks),
                fails=[f"{c[0]} {c[2]}".strip() for c in checks if not c[1]], finished=bool(checks),
                secs=secs, problems=ui_problems(text), shots=len(os.listdir(keep)) if os.path.isdir(keep) else 0)


def main():
    os.makedirs(OUT, exist_ok=True)
    versions = {exe: version_of(exe) for exe in BLENDERS}
    for exe, ver in versions.items():
        os.makedirs(os.path.join(OUT, ver), exist_ok=True)
        print("Blender", ver, exe, flush=True)
    results = {ver: {} for ver in versions.values()}
    # background + zip tests in parallel, GUI tests one after the other (real windows)
    with ThreadPoolExecutor(max_workers=3) as pool:
        bg = {ver: pool.submit(background, exe, ver) for exe, ver in versions.items()}
        zp = {ver: pool.submit(zip_install, exe, ver) for exe, ver in versions.items()}
        for exe, ver in versions.items():
            results[ver]["gui"] = gui(exe, ver)
            print(f"  GUI {ver}: {results[ver]['gui']['passed']}/{results[ver]['gui']['total']}", flush=True)
        for ver in versions.values():
            results[ver]["bg"] = bg[ver].result()
            results[ver]["zip"] = zp[ver].result()
            print(f"  BG  {ver}: {results[ver]['bg']['passed']}/{results[ver]['bg']['total']}  "
                  f"ZIP: {'OK' if results[ver]['zip']['ok'] else 'FAILED'}", flush=True)

    lines = ["# Auto Material Manager PRO - test report", "",
             f"Generated {time.strftime('%Y-%m-%d %H:%M')} with `tests/run_matrix.py` "
             f"(ZIP: `{os.path.basename(ZIP)}`).", "",
             "| Blender | Background tests | GUI test (real window) | ZIP install | Python errors in log |",
             "|---|---|---|---|---|"]
    for ver, r in results.items():
        bgr, g, z = r["bg"], r["gui"], r["zip"]
        problems = len(bgr["problems"]) + len(g["problems"])
        lines.append(f"| {ver} | {bgr['passed']}/{bgr['total']}{' CRASHED' if bgr['crashed'] else ''} | "
                     f"{g['passed']}/{g['total']}{'' if g['finished'] else ' (did not finish)'} | "
                     f"{'OK' if z['ok'] else 'FAILED'} ({sum(1 for c in z['checks'] if c[0] == 'PASS')}/"
                     f"{len(z['checks'])}) | {problems} |")
    for ver, r in results.items():
        lines += ["", f"## Blender {ver}", "", f"- Performance: {r['bg']['perf']}",
                  f"- GUI screenshots: {r['gui']['shots']} (`_test_shots/{ver}`)"]
        for title, items in (("Background failures", r["bg"]["fails"]), ("GUI failures", r["gui"]["fails"]),
                             ("ZIP failures", [c[1] for c in r["zip"]["checks"] if c[0] == 'FAIL']),
                             ("Errors printed by Blender", r["bg"]["problems"] + r["gui"]["problems"])):
            if items:
                lines.append(f"- {title}:")
                lines += [f"  - `{i}`" for i in items[:30]]
    report = os.path.join(HERE, "TEST_REPORT.md")
    with open(report, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print("Logs:", OUT)


if __name__ == "__main__":
    main()
