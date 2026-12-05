"""Telling a target that ran no tests from one whose log only looks that way."""
from __future__ import annotations

from tsel.oracle import empty_run, count_listed, count_ran, usable

# swift test on Swift 6.4.2 prints an empty wrapper suite per unselected bundle, before and after the real one
XCTEST_LOG = """Test Suite 'Selected tests' started at 2026-12-02 10:19:51.775.
Test Suite 'NIOCoreTests.xctest' passed at 2026-12-02 10:19:51.776.
\t Executed 0 tests, with 0 failures (0 unexpected) in 0.000 (0.000) seconds
Test Case '-[NIOBase64Tests.Base64Test testEncode]' started.
Test Case '-[NIOBase64Tests.Base64Test testEncode]' passed (0.001 seconds).
Test Case '-[NIOBase64Tests.Base64Test testDecode]' started.
Test Case '-[NIOBase64Tests.Base64Test testDecode]' passed (0.002 seconds).
"""
EMPTY_LOG = """Test Suite 'Selected tests' passed at 2026-12-02 10:19:51.776.
\t Executed 0 tests, with 0 failures (0 unexpected) in 0.000 (0.000) seconds
"""
LISTING = "NIOBase64Tests.Base64Test/testEncode\nNIOBase64Tests.Base64Test/testDecode\nNIOBase64TestsExtra.A/b\n"


def test_empty_wrapper_suites_do_not_hide_tests_that_ran():
    assert count_ran(XCTEST_LOG) == 2
    assert count_ran(EMPTY_LOG) == 0


def test_swift_testing_and_linux_lines_count():
    assert count_ran("\u2714 Test run with 244 tests in 21 suites passed after 0.284 seconds.") == 244
    assert count_ran("Test run with 0 tests in 0 suites passed after 0.001 seconds.") == 0
    assert count_ran("Test Case 'Base64Test.testEncode' passed (0.001 seconds)") == 1


def test_listing_counts_one_target_only():
    assert count_listed("NIOBase64Tests", LISTING) == 2


def test_listed_tests_that_did_not_run_are_a_harness_error():
    assert empty_run("NIOBase64Tests", LISTING) == {"harness_error": "ran none of 2 listed tests"}
    assert empty_run("EmptyTests", LISTING) == {"zero_tests": True}
    assert "harness_error" in empty_run("NIOBase64Tests", None)


def test_a_revision_with_a_harness_error_is_not_scored():
    ok = {"build": {".": {"code": 0}}, "targets": {"a": {"code": 0}}}
    assert usable(ok)
    assert not usable(None)
    assert not usable({**ok, "build": {".": {"code": 1}}})
    assert not usable({**ok, "targets": {"a": {"code": 0, "harness_error": "x"}}})
