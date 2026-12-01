"""Keep the offline walkthrough's answer key consistent with its sample data."""

import json
from pathlib import Path
import re
import unittest


EXAMPLE = Path(__file__).resolve().parents[1] / "skills" / "mcp-builder" / "examples" / "ap-inventory.json"


class InventoryWalkthrough(unittest.TestCase):
    def test_answer_key_matches_the_documented_contract_and_inventory(self):
        sample = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        schema = sample["tool"]["inputSchema"]
        self.assertEqual(sample["tool"]["name"], "get_access_point")
        self.assertIn("asset_id", schema["required"])
        self.assertEqual(schema["properties"]["asset_id"]["type"], "string")
        id_pattern = re.compile(schema["properties"]["asset_id"]["pattern"])

        inventory = {}
        for record in sample["access_points"]:
            asset_id = record["asset_id"]
            self.assertIsNotNone(id_pattern.fullmatch(asset_id))
            self.assertNotIn(asset_id, inventory)
            inventory[asset_id] = record

        outcomes = set()
        for case in sample["cases"]:
            with self.subTest(case=case["id"]):
                asset_id = case["arguments"].get("asset_id")
                if not isinstance(asset_id, str) or not id_pattern.fullmatch(asset_id):
                    expected = {"rejected": True}
                    outcomes.add("invalid")
                elif asset_id in inventory:
                    expected = {"result": {"access_point": inventory[asset_id]}}
                    outcomes.add("found")
                else:
                    expected = {"result": {"error": "not_found"}}
                    outcomes.add("missing")
                self.assertEqual(case["expected"], expected)
        self.assertEqual(outcomes, {"found", "missing", "invalid"})
