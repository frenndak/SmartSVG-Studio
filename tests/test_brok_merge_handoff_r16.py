"""R16 governance consistency only; no runtime activation or product qualification."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
AGENTS = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
READY = (ROOT / ".automation/READY").read_text(encoding="utf-8")
POLICY = (ROOT / "docs/AUTONOMOUS_INTEGRATION_POLICY_V35.md").read_text(encoding="utf-8")
HANDOFF = (ROOT / "docs/roadmap-v3.5/BROK_MERGE_HANDOFF_R16.md").read_text(encoding="utf-8")
R13 = (ROOT / "docs/roadmap-v3.5/DUAL_PRODUCER_R13_CONTRACT.md").read_text(encoding="utf-8")


class BrokHandoffContractTests(unittest.TestCase):
    def test_explicit_unique_markers_keep_historical_r13(self):
        for marker in ("AUTONOMOUS_MERGE_V34=DISABLED", "AUTONOMOUS_MERGE_V35=ENABLED",
                       "R13_MERGE_EXECUTOR=AGENT_B", "R15_2_BRANCH_PREPARATION=AUTHORIZED",
                       "R16_PRODUCT_HANDOFF=AUTHORIZED", "R16_MERGE_EXECUTOR=BROK"):
            self.assertEqual(READY.splitlines().count(marker), 1)
        for marker in ("R16_PRODUCT_HANDOFF=AUTHORIZED", "R16_MERGE_EXECUTOR=BROK"):
            for contract in (AGENTS, POLICY, HANDOFF):
                self.assertIn(marker, contract)
        self.assertIn("historical R13 markers", AGENTS)

    def test_prepared_state_no_self_activation_or_fallback(self):
        for value in ("OWNER_REVIEW_PENDING / NO_MERGE", "G0 push completed/success",
                      "A et B historiques toujours paused", "reçu", "DRAFT-only",
                      "aucune restauration automatique"):
            self.assertIn(value, HANDOFF)
        self.assertIn("no fallback to A/B and no self-activation", AGENTS)
        self.assertIn("sans retour automatique à B", POLICY)
        self.assertIn("Ceci n'est pas un reçu d'activation", R13)

    def test_independent_later_review_and_exact_head_still_required(self):
        for value in ("Brok cannot be the sole final reviewer", "exact HEAD in a distinct later cycle",
                      "expected_head_sha", "WIP <=3", "one reviewed squash per cycle",
                      "exact-main G0 push success"):
            self.assertIn(value, AGENTS)
        for value in ("vrai", "P0/P1", "non SKIP", "expected_head_sha", "threads non résolus",
                      "G0 push completed/success", "aucune autre fusion"):
            self.assertIn(value, HANDOFF)
        self.assertIn("Une auto-relecture à une heure différente ne remplace pas cette indépendance", POLICY)

    def test_excluded_governance_and_r152_remain_reserved(self):
        for value in ("§7", "§8", "R15.2", "#202–#211", "#208", "DO NOT MERGE"):
            self.assertIn(value, HANDOFF)
        self.assertIn("tests/test_brok_merge_handoff_r16.py", POLICY)
        self.assertIn("are **not transferred**", AGENTS)
        self.assertIn("aucune des PR #202–#211 n'acquiert une admissibilité automatique", POLICY)


if __name__ == "__main__":
    unittest.main()
