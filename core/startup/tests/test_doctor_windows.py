"""Tests for the doctor platform report, --json output and Windows section."""

from __future__ import annotations

import json
import sys

import pytest

from core.startup import doctor

IS_WIN = sys.platform == "win32"


def test_platform_report_has_schema_keys():
    report = doctor._platform_report()
    for key in (
        "platform", "pythonVersion", "raptorVersion", "supported",
        "supportedFeatures", "unsupportedFeatures", "sandbox",
    ):
        assert key in report
    assert isinstance(report["supportedFeatures"], list)
    assert isinstance(report["unsupportedFeatures"], list)
    for key in ("available", "level", "backend"):
        assert key in report["sandbox"]


def test_supported_features_include_utf8():
    report = doctor._platform_report()
    assert "UTF8" in report["supportedFeatures"]


def test_unsupported_features_are_level2():
    report = doctor._platform_report()
    assert "AppContainer" in report["unsupportedFeatures"]
    assert "RestrictedToken" in report["unsupportedFeatures"]


def test_json_mode_prints_valid_json_and_exits_zero(capsys):
    rc = doctor.main(["--json"])
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    assert data["sandbox"]["available"] is True


@pytest.mark.skipif(not IS_WIN, reason="Windows sandbox capabilities")
def test_windows_report_advertises_job_object():
    report = doctor._platform_report()
    assert "JobObject" in report["supportedFeatures"]
    assert report["sandbox"]["backend"] == "job-object"
    assert report["sandbox"]["level"] == "Basic"


@pytest.mark.skipif(not IS_WIN, reason="Windows platform section")
def test_platform_section_text_has_labels():
    text = doctor._platform_section_text()
    for label in (
        "Operating System", "Python Version", "RAPTOR Version",
        "Sandbox Available", "Job Object", "Integrity Level",
    ):
        assert label in text
