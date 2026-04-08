from wx2md.config import AppConfig
from wx2md.doctor import DoctorCheck, run_doctor


def test_run_doctor_returns_warn_exit_code(monkeypatch):
    monkeypatch.setattr("wx2md.doctor._check_python_cli", lambda: DoctorCheck("python_cli", "OK", "ok"))
    monkeypatch.setattr("wx2md.doctor._check_output_dir", lambda _config: DoctorCheck("output_dir", "OK", "ok"))
    monkeypatch.setattr("wx2md.doctor._check_generic_local_deps", lambda: DoctorCheck("generic_local", "WARN", "warn"))
    monkeypatch.setattr("wx2md.doctor._check_baoyu_fetch_skill", lambda _config: DoctorCheck("skill", "OK", "ok"))
    monkeypatch.setattr("wx2md.doctor._check_baoyu_fetch_node_modules", lambda _config: DoctorCheck("node_modules", "OK", "ok"))
    monkeypatch.setattr("wx2md.doctor._check_baoyu_fetch_runtime", lambda _config: DoctorCheck("runtime", "OK", "ok"))
    monkeypatch.setattr("wx2md.doctor._check_web_access_script", lambda: DoctorCheck("script", "OK", "ok"))
    monkeypatch.setattr("wx2md.doctor._check_web_access_health", lambda _config: DoctorCheck("health", "OK", "ok"))

    checks, exit_code = run_doctor(config=AppConfig())

    assert len(checks) == 8
    assert exit_code == 1


def test_run_doctor_returns_fail_exit_code(monkeypatch):
    monkeypatch.setattr("wx2md.doctor._check_python_cli", lambda: DoctorCheck("python_cli", "FAIL", "broken"))
    monkeypatch.setattr("wx2md.doctor._check_output_dir", lambda _config: DoctorCheck("output_dir", "OK", "ok"))
    monkeypatch.setattr("wx2md.doctor._check_generic_local_deps", lambda: DoctorCheck("generic_local", "OK", "ok"))
    monkeypatch.setattr("wx2md.doctor._check_baoyu_fetch_skill", lambda _config: DoctorCheck("skill", "OK", "ok"))
    monkeypatch.setattr("wx2md.doctor._check_baoyu_fetch_node_modules", lambda _config: DoctorCheck("node_modules", "OK", "ok"))
    monkeypatch.setattr("wx2md.doctor._check_baoyu_fetch_runtime", lambda _config: DoctorCheck("runtime", "OK", "ok"))
    monkeypatch.setattr("wx2md.doctor._check_web_access_script", lambda: DoctorCheck("script", "OK", "ok"))
    monkeypatch.setattr("wx2md.doctor._check_web_access_health", lambda _config: DoctorCheck("health", "OK", "ok"))

    checks, exit_code = run_doctor(config=AppConfig())

    assert checks[0].status == "FAIL"
    assert exit_code == 2
