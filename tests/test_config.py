from config.settings import Settings


def test_settings_loads_values_from_dotenv(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "OKX_API_KEY=test-key\n"
        "OKX_SECRET_KEY=test-secret\n"
        "OKX_PASSPHRASE=test-passphrase\n"
        "OKX_FLAG=0\n",
        encoding="utf-8",
    )

    monkeypatch.chdir(tmp_path)
    settings = Settings.from_env()

    assert settings.okx_api_key == "test-key"
    assert settings.okx_secret_key == "test-secret"
    assert settings.okx_passphrase == "test-passphrase"
    assert settings.okx_flag == 0
    assert settings.use_mock is False
