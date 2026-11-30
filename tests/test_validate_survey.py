#!/usr/bin/env python3
import copy
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from validate_survey import load_schema, validate  # noqa: E402


class TestValidateRealSchema(unittest.TestCase):
    def test_real_schema_passes(self):
        schema = load_schema()
        errors = validate(schema)
        self.assertEqual(errors, [], f"real schema should pass, got: {errors}")


class TestValidateNegative(unittest.TestCase):
    """反向对照：故意破坏 schema，确认校验会变红。"""

    def setUp(self):
        self.schema = load_schema()

    def test_too_few_questions(self):
        s = copy.deepcopy(self.schema)
        s["questions"] = s["questions"][:19]
        errors = validate(s)
        self.assertTrue(any("question count" in e for e in errors), errors)

    def test_too_many_questions(self):
        s = copy.deepcopy(self.schema)
        s["questions"] = s["questions"] + [copy.deepcopy(s["questions"][0]) for _ in range(5)]
        errors = validate(s)
        self.assertTrue(any("question count" in e for e in errors), errors)

    def test_forbidden_field_present(self):
        s = copy.deepcopy(self.schema)
        s["questions"][0]["field"] = "phone"
        errors = validate(s)
        self.assertTrue(any("forbidden fields present" in e for e in errors), errors)

    def test_missing_analysis_key(self):
        s = copy.deepcopy(self.schema)
        del s["questions"][0]["analysis"]
        errors = validate(s)
        self.assertTrue(any("missing keys" in e for e in errors), errors)

    def test_few_service_items(self):
        s = copy.deepcopy(self.schema)
        s["satisfaction_service_items"] = s["satisfaction_service_items"][:5]
        errors = validate(s)
        self.assertTrue(any("service items" in e for e in errors), errors)


if __name__ == "__main__":
    unittest.main()
