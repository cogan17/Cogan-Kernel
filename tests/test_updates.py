#!/usr/bin/env python3
"""Offline tests for kernel/updates.py (Cek pembaruan): newest versions against the last build, two languages."""
import base64
import json
import unittest
import zipfile

from kernel import resolve as r
from kernel import updates as u
from kernel import build_history as h

REPO = "cogan17/Cogan-Kernel"
A, D, M = "a" * 40, "d" * 40, "m" * 40
SUSFS_OLD, SUSFS_NEW = "c27ebe93c68e953c248b11bb747ef220ea648373", "27e0a0e42745991ba09d6f96a97bf4b83f41a012"
BAKA_REL, BAKA_MAIN = "b" * 40, "e" * 40
KSU_MAIN = "k" * 40
SUKI_REL, SUKI_BUILTIN = "s" * 40, "t" * 40
SNAP = {"root": "KSUN", "ack": [{"tag": "android14-6.1-2025-09_r36", "commit": "4" * 40, "sublevel": 145},
                                {"tag": "android14-6.1-2026-09_r4", "commit": "1" * 40, "sublevel": 176}],
        "susfs": {"repo": r.SUSFS, "branch": r.SUSFS_BRANCH, "commit": SUSFS_OLD},
        "root_source": {"repo": r.KSUN_FORK, "branch": "dev-susfs", "commit": A, "base": M, "ksu_version": 33405},
        "nomount": {"tag": "v2.2.0"}, "bbg": {"commit": "f" * 40}, "anykernel": {"commit": "9" * 40, "arm64_tools": "8" * 40},
        "neutron": {"tag": "24102026"}, "susfs_sidex": {"commit": "5" * 40}, "susfs_hybrid": {"tag": "v0.5"}}


def commit(sha, date, title):
    return {"sha": sha, "commit": {"committer": {"date": date}, "message": title + "\n\nbody"}}


class FakeNet:
    def history(self):
        return []

    def __init__(self, *, runs=True, ack="android14-6.1-2026-10_r2", susfs=SUSFS_NEW, nomount="v2.3.0",
                 bakasu=("SUSFS diblokir di BakaSU / SUSFS blocked in BakaSU", None), manager=True, sidex="6" * 40,
                 ksu_fits=True, cogansu_wait=None):
        self.runs, self.ack, self.susfs, self.nomount, self.bakasu, self.manager = runs, ack, susfs, nomount, bakasu, manager
        self.ksu_fits_value = ksu_fits
        self.cogansu_wait = cogansu_wait
        self.apis = {
            f"repos/{REPO}/actions/workflows/build-kernel.yml/runs?branch=main&status=completed&per_page=30":
                {"workflow_runs": [{"id": 11, "run_number": 6, "html_url": "https://run/11", "created_at": "2026-10-24T01:00:00Z"}]
                 if runs else []},
            f"repos/{REPO}/actions/runs/11/artifacts?per_page=100": {"artifacts": [
                {"id": 5, "name": "snapshots-6", "expired": False},
                {"id": 6, "name": "1-KERNEL_Cogan-Rothko-ACK-6.1.176_KernelSU-Next+SuSFS_v26.10.24-r6.zip", "expired": False}]},
            f"repos/pershoot/KernelSU-Next/commits/{A}": commit(A, "2026-10-25T02:00:00Z", "kernel: sync"),
            "repos/KernelSU-Next/KernelSU-Next/releases/latest":
                {"tag_name": "v3.4.2", "published_at": "2026-10-01T00:00:00Z", "html_url": "https://ksun/v3.4.2",
                 "body": "## Changes\n![shot](x.png)\n- fix boot\n"},
            "repos/Baka-SU/BakaSU/releases/tags/v1.2.0": {"tag_name": "v1.2.0", "published_at": "2026-10-20T00:00:00Z",
                                                         "html_url": "https://baka/v1.2.0", "body": "BakaSU v1.2.0"},
            "repos/Baka-SU/BakaSU/actions/workflows/build-manager.yml/runs?branch=main&event=push&per_page=5":
                {"workflow_runs": [{"id": 77, "head_sha": BAKA_MAIN, "html_url": "https://baka/run/77"}]},
            "repos/Baka-SU/BakaSU/actions/runs/77/artifacts?per_page=100":
                {"artifacts": [{"name": "Manager-release", "id": 1, "expired": False}]},
            f"repos/Baka-SU/BakaSU/commits/{BAKA_MAIN}": commit(BAKA_MAIN, "2026-10-24T10:00:00Z", "susfs: hooks"),
            "repos/cogan17/hybrid_SusFS/releases?per_page=10": [
                {"tag_name": "v0.5", "draft": False, "prerelease": True, "published_at": "2026-11-16T18:55:31Z",
                 "html_url": "https://hybrid/v0.5", "assets": [{"name": "hybrid_susfs_v0.5.zip", "digest": "sha256:" + "7" * 64,
                                                                 "browser_download_url": "https://hybrid/v0.5.zip"}]}],
            f"repos/maxsteeel/nomount/releases/tags/{nomount}": {"tag_name": nomount, "published_at": "2026-10-23T00:00:00Z",
                                                               "html_url": "https://nomount", "body": "NoMount notes"},
            "repos/maxsteeel/nomount/commits/" + "h" * 40: commit("h" * 40, "2026-10-25T00:00:00Z", "wip"),
            f"repos/maxsteeel/nomount/compare/{nomount}..." + "h" * 40: {"commits": [commit("h" * 40, "2026-10-25T00:00:00Z", "wip")]},
            "repos/maxsteeel/nomount/compare/v2.2.0...v2.3.0": {"commits": [
                commit("1" * 40, "2026-10-22T00:00:00Z", "Fix mount leak on reboot"),
                commit("2" * 40, "2026-10-23T00:00:00Z", "Add overlay support")]},
            "repos/vc-teahouse/Baseband-guard/commits/" + "f" * 40: commit("f" * 40, "2026-10-01T00:00:00Z", "bbg"),
            "repos/osm0sis/AnyKernel3/commits/" + "9" * 40: commit("9" * 40, "2026-09-01T00:00:00Z", "ak3"),
            "repos/Neutron-Toolchains/clang-build-catalogue/releases/latest":
                {"tag_name": "24102026", "published_at": "2026-10-24T00:00:00Z", "html_url": "https://neutron"},
            "repos/sidex15/susfs4ksu-module/actions/workflows/build.yml/runs?branch=v1.5.2%2B&status=success&per_page=5":
                {"workflow_runs": [{"id": 717, "html_url": "https://sidex/717", "head_sha": sidex,
                                    "created_at": "2026-10-17T05:03:21Z"}]},
            "repos/sidex15/susfs4ksu-module/actions/runs/717/artifacts?per_page=100":
                {"artifacts": [{"name": "release-1.5.2+_6666666", "id": 9, "expired": False}]},
            "repos/sidex15/susfs4ksu-module/compare/" + "5" * 40 + "..." + "6" * 40: {"commits": [
                commit("6" * 40, "2026-10-17T05:03:21Z", "scripts: customize: Implement hot-install")]},
            "repos/tiann/KernelSU/actions/workflows/build-manager.yml/runs?branch=main&event=push&status=success&per_page=5":
                {"workflow_runs": [{"id": 88, "head_sha": KSU_MAIN, "html_url": "https://ksu/run/88"}]},
            "repos/tiann/KernelSU/actions/runs/88/artifacts?per_page=100":
                {"artifacts": [{"name": "manager", "id": 3, "expired": False}]},
            f"repos/tiann/KernelSU/commits/{KSU_MAIN}": commit(KSU_MAIN, "2026-11-01T06:00:00Z", "kernel: fix selinux"),
            "repos/tiann/KernelSU/releases/latest": {"tag_name": "v3.3.1", "published_at": "2026-10-12T00:00:00Z",
                                                     "html_url": "https://ksu/v3.3.1", "body": "KernelSU v3.3.1"},
            "repos/SukiSU-Ultra/SukiSU-Ultra/releases/tags/v4.3.0":
                {"tag_name": "v4.3.0", "published_at": "2026-10-29T07:28:09Z", "html_url": "https://suki/v4.3.0",
                 "body": "SukiSU v4.3.0"},
            f"repos/SukiSU-Ultra/SukiSU-Ultra/commits/{SUKI_BUILTIN}":
                commit(SUKI_BUILTIN, "2026-11-01T15:59:33Z", "kernel: Fix mount_hide crash"),
            "repos/cogan17/CoganSU/releases/tags/v26.11.04-r1":
                {"tag_name": "v26.11.04-r1", "published_at": "2026-11-04T01:00:00Z", "html_url": "https://cogansu/r1",
                 "body": "CoganSU r1"},
            "repos/WildKernels/kernel_patches/commits?path=common/unicode_bypass_fix_6.1%2B.patch&per_page=5":
                [commit("u" * 40, "2026-10-10T00:00:00Z", "unicode fix")],
        }

    def api(self, path):
        if path not in self.apis:
            raise OSError(f"no fake for {path}")
        return self.apis[path]

    def gitlab(self, path):
        return {f"/repository/commits/{self.susfs}": {"created_at": "2026-10-24T19:44:31.000+08:00"},
                f"/repository/compare?from={SUSFS_OLD}&to={self.susfs}": {"commits": [
                    {"id": "3" * 40, "created_at": "2026-10-20T10:00:00+08:00", "title": "kernel: Fix crash in sus_path"},
                    {"id": self.susfs, "created_at": "2026-10-24T19:44:31+08:00", "title": "kernel & KernelSU: Sync with upstream"}]},
                }[path]

    def http(self, url):
        if url.endswith("/Makefile?format=TEXT"):
            return base64.b64encode(b"VERSION = 6\nPATCHLEVEL = 1\nSUBLEVEL = 180\n")
        if url.endswith("?format=JSON"):
            return b")]}'\n" + json.dumps({"committer": {"time": "Thu Oct 22 05:25:51 2026 +0000"}}).encode()
        if "susfs.h" in url:
            return b'#define SUSFS_VERSION "v2.3.1"\n'
        raise OSError(url)

    def ls_remote(self, url, *patterns):
        table = {
            r.ACK: {f"refs/tags/{self.ack}": "7" * 40, "refs/tags/android14-6.1-2026-09_r4": "1" * 40},
            r.SUSFS: {f"refs/heads/{r.SUSFS_BRANCH}": self.susfs},
            r.KSUN_FORK: {"refs/heads/dev-susfs": A, "refs/heads/dev": D},
            r.BAKASU: {"refs/tags/v1.2.0": BAKA_REL, "refs/tags/v1.1.0": "0" * 40},
            r.NOMOUNT: {f"refs/tags/{self.nomount}": "n" * 40, "refs/tags/v2.2.0": "o" * 40, "HEAD": "h" * 40},
            r.BBG: {"refs/heads/main": "f" * 40},
            r.ANYKERNEL: {"HEAD": "9" * 40, "refs/heads/arm64-tools": "8" * 40},
            r.COGANSU: {"refs/tags/v26.11.04-r1": "c" * 40, "refs/heads/main": "c" * 40},
            r.SUKISU: {"refs/tags/v4.3.0": SUKI_REL, "refs/tags/v4.2.1-r2": "0" * 40,
                       f"refs/heads/{r.SUKISU_BUILTIN}": SUKI_BUILTIN},
        }[url]
        return {k: v for k, v in table.items() if k in patterns or any(p.endswith("*") and k.startswith(p[:-1]) for p in patterns)}

    def download(self, repo, artifact, dest):
        with zipfile.ZipFile(dest, "w") as archive:
            archive.writestr("KSUN.json", json.dumps(SNAP))
            archive.writestr("BSU.json", json.dumps({"root": "BSU", "wait": {"id": "tunggu", "en": "wait"}}))

    def ksun_manager(self, base):
        if not self.manager:
            raise r.Wait("Tunggu build CI resmi manager KernelSU Next.", "Wait for the official KernelSU Next CI manager build.")
        return {"run": 1}

    def ksu_version(self, head, dev):
        return M, 33410

    def bakasu_ready(self, release, main, susfs):
        return self.bakasu

    def ksu_fits(self, main, susfs):
        return self.ksu_fits_value

    def cogansu_susfs(self, tag, sha, susfs):
        self.cogansu_asked = (tag, sha, susfs)
        return self.cogansu_wait

    def sukisu_ready(self, builtin, susfs):
        return None


class UpdatesTest(unittest.TestCase):
    def run_check(self, **kwargs):
        builds, found = u.gather(FakeNet(**kwargs), REPO)
        return builds, {e["key"]: e for e in found}, u.summary(builds, found)

    def test_cogansu_release_is_checked_against_the_newest_susfs(self):
        net = FakeNet()
        found = {e["key"]: e for e in u.gather(net, REPO)[1]}["cogansu"]
        self.assertEqual(net.cogansu_asked[:2], ("v26.11.04-r1", "c" * 40))
        self.assertIn("untuk CoganSU v26.11.04-r1: cocok", found["lines"][-1]["id"])
        self.assertIn("for CoganSU v26.11.04-r1: fits", found["lines"][-1]["en"])
        self.assertEqual(found["status"], "off")                         # never built, nothing to wait for

    def test_cogansu_behind_kernelsu_is_a_build_to_run_not_a_wait(self):
        # Owner 2026-11-07: Build CoganSU merges KernelSU main by itself; "tunggu" only for a main developer.
        action = r.BuildFirst("Jalankan Build CoganSU dengan Release Type Release: ia menggabung KernelSU main otomatis.",
                              "Run Build CoganSU with Release Type Release: it merges KernelSU main by itself.")
        _, found, text = self.run_check(cogansu_wait=action)
        self.assertEqual(found["cogansu"]["status"], "new")
        self.assertIsNone(found["cogansu"]["wait"])
        self.assertIn("➡️ Jalankan Build CoganSU", found["cogansu"]["lines"][-1]["id"])
        self.assertNotIn("CoganSU: Jalankan", text)                    # not listed under "Belum bisa dibangun"

    def test_cogansu_waits_for_what_resolve_names(self):
        # Owner 2026-11-07: the same reason as the Builder (resolve.cogansu_susfs_wait), not always "simonpunk".
        wait = r.Wait("Tunggu simonpunk menyesuaikan SUSFS dengan KernelSU.",
                      "Wait for simonpunk to adapt SUSFS to KernelSU.")
        _, found, text = self.run_check(cogansu_wait=wait)
        self.assertEqual(found["cogansu"]["status"], "wait")
        self.assertEqual(found["cogansu"]["wait"], {"id": wait.id_text, "en": wait.en_text})
        self.assertIn("untuk CoganSU v26.11.04-r1: belum cocok", found["cogansu"]["lines"][-1]["id"])
        self.assertIn("Tunggu simonpunk menyesuaikan SUSFS dengan KernelSU", text)
        self.assertIn("Wait for simonpunk to adapt SUSFS to KernelSU", text)

    def test_newer_components_ask_for_a_build(self):
        builds, found, text = self.run_check()
        self.assertEqual(builds["KSUN"]["run"], 6)
        self.assertNotIn("BSU", builds)                                    # its snapshot only waited
        statuses = {k: e["status"] for k, e in found.items()}
        self.assertEqual(statuses, {"ack": "new", "susfs": "new", "sidex": "new", "hybrid": "same", "ksun": "same", "bakasu": "unknown", "ksu": "off", "sukisu": "off", "cogansu": "off", "nomount": "new",
                                    "bbg": "same", "anykernel": "same", "neutron": "same", "unicode": "off"})
        self.assertIn("🆕 **Ada pembaruan: ACK android14-6.1, SUSFS (simonpunk), SUSFS modul (sidex15), NoMount.** "
                      "Silakan jalankan **Cogan Kernel Builder**", text)
        self.assertIn("🆕 **Updates: ACK android14-6.1, SUSFS (simonpunk), SUSFS modul (sidex15), NoMount.** Run **Cogan Kernel Builder**", text)
        self.assertIn("CI: release-1.5.2+_6666666 `666666666666` (17 Okt 2026 12.03 WIB)", text)
        self.assertIn("Tanpa rilis: Builder mengambil build CI terbarunya (cabang v1.5.2+).", text)
        self.assertIn("scripts: customize: Implement hot-install", text)
        self.assertIn("Rilis ACK baru: `android14-6.1-2026-10_r2`", text)
        self.assertIn("| `android14-6.1-2026-09_r4` | Stabil: `android14-6.1-2026-10_r2` (6.1.180, 22 Okt 2026 12.25 WIB) |", text)
        self.assertIn("CI: v2.3.1 `27e0a0e42745` (24 Okt 2026 18.44 WIB)", text)   # +08:00 → WIB
        self.assertIn("CI: dev-susfs `aaaaaaaaaaaa` (33410, 25 Okt 2026 09.00 WIB)", text)
        # What is new and what was fixed, newest first, in their developers' words.
        susfs = text[text.index("**SUSFS (simonpunk)**"):text.index("**KernelSU Next**")]
        self.assertLess(susfs.index("🔧 Perbaikan"), susfs.index("Fix crash in sus_path"))
        self.assertLess(susfs.index("✨ Baru"), susfs.index("Sync with upstream"))
        self.assertIn("Fix mount leak on reboot", text)
        self.assertIn("1 commit di main sesudah v2.3.0 (belum dirilis; Builder memakai rilis)", text)
        self.assertIn("CI lebih baru dari rilis stabil", text)               # KernelSU Next dev-susfs after v3.4.2
        self.assertIn("Manager CI resmi untuk commit ini: ada", text)
        # BakaSU: the release is blocked, main is ready, as resolve.py decides.
        self.assertIn("Rilis v1.2.0: SUSFS diblokir di BakaSU / SUSFS blocked in BakaSU", text)
        self.assertIn(f"main `{BAKA_MAIN[:8]}`: siap untuk SUSFS terbaru", text)
        self.assertIn(f"Builder akan memakai: main `{BAKA_MAIN[:8]}` (CI)", text)
        self.assertIn("Build terakhir: KernelSU Next [run #6](https://run/11) (24 Okt 2026 08.00 WIB).", text)
        self.assertIn("Build terakhir tanpa Unicode fix.", text)
        self.assertLess(text.index("🇮🇩"), text.index("🇬🇧"))
        self.assertNotIn("![shot]", text)                                     # release notes without images

    def test_ack_reports_a_later_release_on_an_older_built_branch(self):
        # Cek pembaruan run 46 (14 Des 2026): 2026-06_r22 (6.1.172) sorted below the built 2026-09_r10 and was not
        # reported. Later releases on a built branch count; a branch that was never built (2025-08) does not.
        import base64

        class Net:
            def ls_remote(self, url, pattern):
                return {f"refs/tags/android14-6.1-{t}": str(i) * 40 for i, t in enumerate(
                    ("2026-12_r1", "2026-09_r11", "2026-09_r10", "2026-06_r22", "2026-06_r21", "2025-08_r12"))}

            def http(self, url):
                if "Makefile" in url:
                    return base64.b64encode(b"SUBLEVEL = 182\n")
                return b")]}'\n" + json.dumps({"committer": {"time": "Tue Dec 01 17:31:18 2026 +0000"}}).encode()

        def builds(*tags):
            return {"KSU": {"snap": {"ack": [{"tag": f"android14-6.1-{t}"} for t in tags]}}}

        found = u.check_ack(Net(), builds("2026-06_r21", "2026-09_r10"))
        self.assertEqual(found["status"], "new")
        self.assertEqual(found["lines"][0]["id"], "Rilis ACK baru: `android14-6.1-2026-12_r1`, "
                                                  "`android14-6.1-2026-09_r11`, `android14-6.1-2026-06_r22`")
        # Only the 172 branch moved: still new, and the newest stable tag is not what was built.
        found = u.check_ack(Net(), builds("2026-06_r21", "2026-09_r11", "2026-12_r1"))
        self.assertEqual(found["status"], "new")
        self.assertEqual(found["lines"][0]["en"], "New ACK releases: `android14-6.1-2026-06_r22`")
        found = u.check_ack(Net(), builds("2026-06_r22", "2026-09_r11", "2026-12_r1"))
        self.assertEqual(found["status"], "same")
        self.assertEqual(found["lines"], [])

    def test_all_the_same_and_bakasu_blocked(self):
        _, found, text = self.run_check(ack="android14-6.1-2026-09_r4", susfs=SUSFS_OLD, nomount="v2.2.0", sidex="5" * 40,
                                        bakasu=("SUSFS diblokir di BakaSU / SUSFS blocked in BakaSU", "`my_setprocattr` missing"))
        self.assertIn("✅ **Semua komponen sama dengan build terakhir.** Belum perlu build.", text)
        self.assertIn("✅ **Every component equals the last build.** No build needed yet.", text)
        self.assertEqual(found["bakasu"]["status"], "wait")
        self.assertIn("⏳ **Belum bisa dibangun:**", text)
        self.assertIn("- BakaSU: Tunggu pengembang BakaSU: rilis v1.2.0 dan main belum siap untuk SUSFS terbaru", text)
        self.assertIn("- BakaSU: Wait for the BakaSU developer: release v1.2.0 and main are not ready", text)

    def test_hybrid_susfs_newest_release_and_its_pre_release_mark(self):
        # Owner 2026-11-17: hybrid_susfs ships as file 6; Cek pembaruan shows its newest release.
        _, found, text = self.run_check()
        hybrid = found["hybrid"]
        self.assertEqual((hybrid["status"], hybrid["stable"]["label"]), ("same", "v0.5"))
        self.assertIn({"id": "Rilis ini pra-rilis (Pre-release).", "en": "This release is a pre-release."}, hybrid["lines"])
        self.assertIn("| SUSFS modul (hybrid_susfs) | v0.5 |", text)

    def test_a_missing_ci_manager_is_a_wait(self):
        _, found, text = self.run_check(manager=False)
        self.assertEqual(found["ksun"]["status"], "wait")
        self.assertIn("- KernelSU Next: Tunggu build CI resmi manager KernelSU Next.", text)

    def test_without_a_last_build_the_newest_versions_still_show(self):
        builds, found, text = self.run_check(runs=False)
        self.assertEqual(builds, {})
        self.assertIn("Riwayat build belum tersedia; log atau artifact mungkin sudah dihapus atau kedaluwarsa.", text)
        self.assertNotIn("belum pernah dibangun", text)
        self.assertNotIn("Ada pembaruan", text)
        self.assertEqual(found["susfs"]["status"], "unknown")

    def saved_build(self, run_id=11, root="KSUN"):
        return {"schema": 1, "id": run_id, "attempt": 1, "number": 6, "date": "2026-10-24T01:00:00Z",
                "url": f"https://run/{run_id}", "branch": "main", "sha": A,
                "builds": [{"root": root, "sublevel": 176, "status": "ok", "snap": {**SNAP, "root": root}, "env": {}}]}

    def test_deleted_runs_and_artifacts_do_not_remove_last_build_or_status(self):
        net = FakeNet(runs=False)
        # Nothing remains in Actions. Only the Markdown record supplies the baseline.
        net.history = lambda: [h.parse(h.markdown(self.saved_build()))]
        builds, found = u.gather(net, REPO)
        entries = {e["key"]: e for e in found}
        self.assertEqual(builds["KSUN"]["run_id"], 11)
        self.assertEqual(entries["ksun"]["status"], "same")
        self.assertEqual(entries["susfs"]["status"], "new")
        self.assertEqual(entries["nomount"]["base"]["label"], "v2.2.0")
        text = u.summary(builds, found)
        self.assertIn("kernel/history/run-11-1.md", text)
        self.assertNotIn("Riwayat build belum tersedia", text)
        self.assertNotIn("belum pernah dibangun", text)

    def test_actions_outage_does_not_hide_permanent_history(self):
        net = FakeNet(runs=False)
        net.history = lambda: [self.saved_build()]
        del net.apis[f"repos/{REPO}/actions/workflows/build-kernel.yml/runs?branch=main&status=completed&per_page=30"]
        builds = u.last_builds(net, REPO)
        self.assertEqual(builds["KSUN"]["run_id"], 11)
        self.assertIn("error", builds)

    def test_newer_live_build_can_replace_older_saved_build(self):
        net = FakeNet()
        net.history = lambda: [self.saved_build(10)]
        builds = u.last_builds(net, REPO)
        self.assertEqual(builds["KSUN"]["run_id"], 11)
        self.assertEqual([a["sublevel"] for a in builds["KSUN"]["snap"]["ack"]], [176])

    def test_already_saved_run_needs_no_artifacts(self):
        net = FakeNet()
        net.history = lambda: [self.saved_build(), self.saved_build(root="BSU")]
        del net.apis[f"repos/{REPO}/actions/runs/11/artifacts?per_page=100"]
        builds = u.last_builds(net, REPO)
        self.assertEqual(set(builds), {"KSUN", "BSU"})

    def test_missing_component_history_does_not_claim_everything_is_the_same(self):
        build = {"KSUN": {"run": 1, "url": "https://run/1", "date": ""}}
        text = u.summary(build, [u.item("ack", "ACK", status="unknown")])
        self.assertIn("Sebagian komponen belum dapat dibandingkan", text)
        self.assertNotIn("Semua komponen sama", text)

    def test_one_source_down_does_not_hide_the_others(self):
        net = FakeNet()
        del net.apis["repos/Neutron-Toolchains/clang-build-catalogue/releases/latest"]
        builds, found = u.gather(net, REPO)
        entries = {e["key"]: e for e in found}
        self.assertEqual(entries["neutron"]["status"], "error")
        self.assertEqual(entries["susfs"]["status"], "new")
        self.assertIn("⚠️ tidak bisa dicek: no fake for", u.summary(builds, found))

    def test_dates_and_helpers(self):
        self.assertEqual(u.when("2026-10-25T17:05:00Z", "id"), "26 Okt 2026 00.05 WIB")
        self.assertEqual(u.when("2026-08-25T17:05:00Z", "en"), "26 Aug 2026 00:05 WIB")
        self.assertEqual(u.gitiles_time("Thu Oct 22 05:25:51 2026 +0000"), "2026-10-22T05:25:51+00:00")
        fixes, news = u.split_changes([{"title": "Fix leak"}, {"title": "fix(susfs): x"}, {"title": "Add prefix"},
                                       {"title": "Revert hooks"}, {"title": "Prefix fixture"}])
        self.assertEqual([c["title"] for c in fixes], ["Fix leak", "fix(susfs): x", "Revert hooks"])
        self.assertEqual([c["title"] for c in news], ["Add prefix", "Prefix fixture"])


if __name__ == "__main__":
    unittest.main()
