"""Exercise route snapshots and the outcome transaction at the Frappe boundary."""
import hashlib
import importlib
import json
import sys
import types
import unittest
from unittest.mock import Mock, patch


class RouteTests(unittest.TestCase):
    def setUp(self):
        self.frappe = types.ModuleType("frappe")
        self.frappe.whitelist = lambda **kwargs: lambda fn: fn
        self.frappe.parse_json = lambda value: value
        self.frappe.session = types.SimpleNamespace(user="agent@example.com")
        self.frappe.PermissionError = PermissionError
        self.frappe.has_permission = Mock(return_value=True)
        self.frappe.db = Mock()
        self.frappe.db.get_value.return_value = None
        self.frappe.get_doc = Mock()
        self.frappe.get_all = Mock(return_value=[types.SimpleNamespace(name="PLAN-1")])

        def throw(message, error=ValueError):
            raise error(message)

        self.frappe.throw = throw
        utils = types.ModuleType("frappe.utils")
        utils.getdate = Mock()
        records = types.ModuleType("av_field.records")
        records.require_agent = Mock()
        with patch.dict(sys.modules, {
            "frappe": self.frappe, "frappe.utils": utils, "av_field.records": records,
        }):
            spec = importlib.util.find_spec("av_field.routes")
            self.routes = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(self.routes)

        self.user = self.frappe.session.user
        self.op = {
            "id": "323da969-8049-4119-9235-a7e8f0b0e380",
            "kind": "route_outcome", "version": 1, "recorded_at": "2026-12-03T09:00:00Z",
            "payload": {"plan": "PLAN-1", "stop": "STOP-1", "outcome": "Done"},
        }
        self.stop = types.SimpleNamespace(
            name="STOP-1", customer="CUST-1", address="ADDR-1", outlet=None,
            status="Pending", sequence=1,
        )
        self.plan = types.SimpleNamespace(
            name="PLAN-1", salesperson=self.user, status="Published",
            route_date="2026-12-03", zone=None, stops=[self.stop], save=Mock(),
        )

    def test_retry_rereads_ack_after_lock_even_when_stop_is_resolved(self):
        self.stop.status = "Done"
        digest = hashlib.sha256(
            json.dumps(self.op, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        existing = types.SimpleNamespace(name="LOG-1", salesperson=self.user, payload_hash=digest)
        self.frappe.db.get_value.side_effect = [None, existing]
        self.frappe.get_doc.return_value = self.plan

        ack = self.routes.record_outcome(self.op, self.user)

        self.assertTrue(ack["duplicate"])
        self.assertEqual(ack["name"], "LOG-1")
        self.frappe.get_doc.assert_called_once_with("Field Route Plan", "PLAN-1", for_update=True)
        self.assertTrue(self.frappe.db.get_value.call_args.kwargs["for_update"])
        self.plan.save.assert_not_called()

    def test_second_distinct_outcome_cannot_overwrite_resolved_stop(self):
        self.stop.status = "Done"
        self.frappe.get_doc.return_value = self.plan

        with self.assertRaisesRegex(ValueError, "already resolved"):
            self.routes.record_outcome(self.op, self.user)

        self.frappe.get_doc.assert_called_once()
        self.plan.save.assert_not_called()

    def test_permissions_filter_route_snapshot_and_block_stale_outcome(self):
        self.frappe.get_doc.return_value = self.plan
        self.frappe.has_permission.side_effect = lambda doctype, *args, **kwargs: doctype != "Address"

        self.assertEqual(self.routes.my_routes(self.user)["rows"][0]["stops"], [])
        with self.assertRaisesRegex(ValueError, "access|Access"):
            self.routes.record_outcome(self.op, self.user)

        self.plan.save.assert_not_called()

    def test_only_assigned_user_can_record_outcome(self):
        self.plan.salesperson = "another-agent@example.com"
        self.frappe.get_doc.return_value = self.plan

        with self.assertRaises(PermissionError):
            self.routes.record_outcome(self.op, self.user)

        self.plan.save.assert_not_called()
