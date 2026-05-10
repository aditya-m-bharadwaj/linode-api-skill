"""Smoke tests for the safety classifier in bin/linode-api-skill.

Run with:
    python3 -m unittest discover tests

These tests are deliberately offline and stdlib-only — they load
bin/linode-api-skill via importlib.machinery.SourceFileLoader and exercise the
classifier directly. No network, no token required.
"""

from __future__ import annotations

import importlib.machinery
import pathlib
import unittest


REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
LOADER = importlib.machinery.SourceFileLoader("linode_ctl", str(REPO_ROOT / "bin" / "linode-api-skill"))
lc = LOADER.load_module()


class TestNormalizePath(unittest.TestCase):
    def test_numeric_segments_become_id(self):
        self.assertEqual(lc._normalize_path("/linode/instances/12345"), "/linode/instances/{id}")

    def test_nested_numeric_segments(self):
        self.assertEqual(
            lc._normalize_path("/linode/instances/12/configs/77"),
            "/linode/instances/{id}/configs/{id}",
        )

    def test_string_segments_preserved(self):
        self.assertEqual(lc._normalize_path("/domains/example.com"), "/domains/example.com")

    def test_strips_v4_prefix(self):
        # Paths copied from techdocs.akamai.com/linode-api/ include `/v4`.
        # The classifier table is keyed without it, so _normalize_path must strip it.
        self.assertEqual(lc._normalize_path("/v4/linode/instances"), "/linode/instances")
        self.assertEqual(
            lc._normalize_path("/v4/linode/instances/12345"),
            "/linode/instances/{id}",
        )

    def test_does_not_strip_unrelated_prefix(self):
        # Only the literal `/v4` prefix should be stripped — paths that merely
        # contain `v4` elsewhere stay intact.
        self.assertEqual(lc._normalize_path("/v40/foo"), "/v40/foo")
        self.assertEqual(lc._normalize_path("/foo/v4/bar"), "/foo/v4/bar")


class TestClassify(unittest.TestCase):
    def test_get_is_read(self):
        cls, flags, _why = lc.classify("GET", "/linode/instances")
        self.assertEqual(cls, "read")
        self.assertEqual(flags, [])

    def test_post_create_instance_is_billable(self):
        cls, flags, _why = lc.classify("POST", "/linode/instances")
        self.assertEqual(cls, "billable")
        self.assertIn("--yes", flags)
        self.assertIn("--i-understand-billing", flags)

    def test_clone_is_billable(self):
        cls, _flags, _why = lc.classify("POST", "/linode/instances/12345/clone")
        self.assertEqual(cls, "billable")

    def test_delete_is_destructive_with_confirm_id(self):
        cls, flags, _why = lc.classify("DELETE", "/linode/instances/12345")
        self.assertEqual(cls, "destructive")
        self.assertIn("--confirm-id", flags)

    def test_delete_with_string_tail(self):
        cls, _flags, _why = lc.classify("DELETE", "/domains/example.com")
        self.assertEqual(cls, "destructive")

    def test_payments_is_financial(self):
        cls, flags, _why = lc.classify("POST", "/account/payments")
        self.assertEqual(cls, "financial")
        self.assertIn("--allow-financial", flags)

    def test_payment_methods_delete_is_financial_not_destructive(self):
        cls, _flags, _why = lc.classify("DELETE", "/account/payment-methods/4242")
        self.assertEqual(cls, "financial")

    def test_tokens_create_is_privilege(self):
        cls, flags, _why = lc.classify("POST", "/profile/tokens")
        self.assertEqual(cls, "privilege")
        self.assertIn("--allow-privilege", flags)

    def test_users_grants_is_privilege(self):
        cls, _flags, _why = lc.classify("PUT", "/account/users/myuser/grants")
        self.assertEqual(cls, "privilege")

    def test_unknown_post_defaults_to_mutating(self):
        cls, flags, _why = lc.classify("POST", "/some/future/endpoint")
        self.assertEqual(cls, "mutating")
        self.assertEqual(flags, ["--yes"])

    def test_unknown_delete_defaults_to_destructive(self):
        cls, _flags, _why = lc.classify("DELETE", "/some/future/endpoint/42")
        self.assertEqual(cls, "destructive")

    def test_method_case_insensitive(self):
        cls_lower, _, _ = lc.classify("get", "/linode/instances")
        cls_upper, _, _ = lc.classify("GET", "/linode/instances")
        self.assertEqual(cls_lower, cls_upper)

    def test_resize_is_named_mutating(self):
        cls, flags, _why = lc.classify("POST", "/linode/instances/77/resize")
        self.assertEqual(cls, "mutating")
        self.assertEqual(flags, ["--yes"])

    def test_v4_prefix_create_instance_is_billable(self):
        # User-typed paths copied from the public docs include `/v4`. Before
        # the prefix-strip fix this fell through to `mutating`, missing the
        # billable gate.
        cls, flags, _why = lc.classify("POST", "/v4/linode/instances")
        self.assertEqual(cls, "billable")
        self.assertIn("--i-understand-billing", flags)

    def test_v4_prefix_payments_is_financial(self):
        cls, _flags, _why = lc.classify("POST", "/v4/account/payments")
        self.assertEqual(cls, "financial")

    def test_v4_prefix_delete_is_destructive(self):
        cls, _flags, _why = lc.classify("DELETE", "/v4/linode/instances/12345")
        self.assertEqual(cls, "destructive")

    def test_create_firewall_is_mutating_not_billable(self):
        # Linode Cloud Firewalls are free; the canonical path is
        # /networking/firewalls (not /firewalls).
        cls, flags, _why = lc.classify("POST", "/v4/networking/firewalls")
        self.assertEqual(cls, "mutating")
        self.assertEqual(flags, ["--yes"])

    def test_ipv4_assign_is_mutating(self):
        # Reassigning existing IPs does not allocate new ones, so this is
        # mutating (not billable). Caught during live testing — earlier
        # table key was the never-matching "/networking/ips/assign".
        cls, flags, _why = lc.classify("POST", "/v4/networking/ipv4/assign")
        self.assertEqual(cls, "mutating")
        self.assertEqual(flags, ["--yes"])

    def test_ipv4_share_is_mutating(self):
        cls, flags, _why = lc.classify("POST", "/v4/networking/ipv4/share")
        self.assertEqual(cls, "mutating")
        self.assertEqual(flags, ["--yes"])

    def test_allocate_new_ipv4_is_still_billable(self):
        # Allocating a NEW IPv4 (extra IP) IS billable. Make sure the
        # firewalls/ipv4-assign cleanup didn't accidentally remove this.
        cls, flags, _why = lc.classify("POST", "/v4/networking/ips")
        self.assertEqual(cls, "billable")
        self.assertIn("--i-understand-billing", flags)


class TestPathValidation(unittest.TestCase):
    def test_rejects_traversal_dotdot(self):
        with self.assertRaises(lc.CtlError):
            lc._validate_path("/../../etc/passwd")

    def test_rejects_traversal_dot(self):
        with self.assertRaises(lc.CtlError):
            lc._validate_path("/./linode/instances")

    def test_rejects_url_encoded_percent(self):
        with self.assertRaises(lc.CtlError):
            lc._validate_path("/linode/instances/%2e%2e/etc")

    def test_rejects_unsupported_chars(self):
        for bad in ["/foo?x=1", "/foo#frag", "/foo bar", "/foo\\bar"]:
            with self.subTest(path=bad), self.assertRaises(lc.CtlError):
                lc._validate_path(bad)

    def test_accepts_normal_paths(self):
        for good in ["/linode/instances", "/linode/instances/12345/configs",
                     "/domains/example.com", "/object-storage/buckets/us-east-1/my-bucket"]:
            with self.subTest(path=good):
                lc._validate_path(good)  # should not raise


class TestTokenStoreHelpers(unittest.TestCase):
    def test_no_gui_error_returns_ctlerror(self):
        err = lc._no_gui_error()
        self.assertIsInstance(err, lc.CtlError)

    def test_has_display_returns_bool(self):
        self.assertIsInstance(lc._has_display(), bool)

    def test_platform_known(self):
        self.assertIn(lc._platform(), {"macos", "linux", "windows", "unknown"})


if __name__ == "__main__":
    unittest.main()
