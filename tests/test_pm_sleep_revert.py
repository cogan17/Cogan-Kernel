#!/usr/bin/env python3
"""Issue #199: ACK 6.1.182 has stable 6.1.181's "PM: sleep: Use complete() in device_pm_sleep_init()", which hangs
resume after an aborted suspend on 6.1. build.sh applies stable 6.1.187's revert where the ACK has complete(),
skips it where the ACK keeps complete_all(), and stops on anything else."""
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATCH = ROOT / "kernel/patches/pm-sleep-init-complete-all.patch"
BLOCK = re.search(r"^# Resume hang after an aborted suspend.*?^echo \"::endgroup::\"$", (ROOT / "kernel/build.sh").read_text(),
                  re.S | re.M)[0]
# drivers/base/power/main.c of ACK android14-6.1-2026-12_r2 (6.1.182) around the two hunks.
BROKEN = """void device_pm_sleep_init(struct device *dev)
{
	dev->power.is_prepared = false;
	dev->power.is_suspended = false;
	dev->power.is_noirq_suspended = false;
	dev->power.is_late_suspended = false;
	init_completion(&dev->power.completion);
	complete(&dev->power.completion);
	dev->power.wakeup = NULL;
	INIT_LIST_HEAD(&dev->power.entry);
}

static void dpm_wait(struct device *dev, bool async)
{
	if (!dev)
		return;

	/* Devices with no PM support don't use the completion. */
	if (dev->power.no_pm)
		return;

	if (async || (pm_async_enabled && dev->power.async_suspend))
		wait_for_completion(&dev->power.completion);
}

static void dpm_async_fn(struct device *dev)
{
	reinit_completion(&dev->power.completion);
}
"""
# The same part of ACK android14-6.1-2026-09_r11 (6.1.176), which never hung.
GOOD = BROKEN.replace("\tcomplete(&dev->power.completion);", "\tcomplete_all(&dev->power.completion);").replace(
    "\t/* Devices with no PM support don't use the completion. */\n\tif (dev->power.no_pm)\n\t\treturn;\n\n", "")


class PmSleepRevertTest(unittest.TestCase):
    def run_block(self, text):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "drivers/base/power/main.c")
            path.parent.mkdir(parents=True)
            path.write_text(text)
            subprocess.run(["git", "init", "-q", tmp], check=True)
            script = ('set -euo pipefail; log() { echo "[+] $*"; }; group() { :; }; fail() { echo "FAIL $*"; exit 1; }\n'
                      'apply() { git -C "$KSRC" apply --whitespace=nowarn "$1"; }\n' + BLOCK + '\necho "STATE=$PM_SLEEP_INIT"')
            result = subprocess.run(["bash", "-c", script], capture_output=True, text=True,
                                    env={"KSRC": tmp, "HERE": str(ROOT / "kernel"), "ACK_TAG": "t", "SUBLEVEL": "182",
                                         "PATH": "/usr/bin:/bin"})
            return result, path.read_text()

    def test_the_patch_is_the_stable_revert(self):
        text = PATCH.read_text()
        self.assertIn("From 3dfb3f82e043471fb166cd8962b58bfd2e53117f", text)
        self.assertIn("This reverts commit 2fe7ebb3d50c8571a9dbfeaf900f34f4c58f6bd6.", text)

    def test_reverted_on_6_1_182(self):
        result, text = self.run_block(BROKEN)
        self.assertIn("STATE=reverted", result.stdout, result.stdout + result.stderr)
        self.assertEqual(text, GOOD)

    def test_left_alone_where_the_ack_keeps_complete_all(self):
        result, text = self.run_block(GOOD)
        self.assertIn("STATE=present", result.stdout, result.stdout + result.stderr)
        self.assertEqual(text, GOOD)

    def test_anything_else_stops_the_build(self):
        result, _ = self.run_block(GOOD.replace("\tcomplete_all(&dev->power.completion);\n", ""))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("FAIL device_pm_sleep_init() in ACK t", result.stdout)


if __name__ == "__main__":
    unittest.main()
