@echo off
setlocal
set "SHIELD_DIR=%~dp0.."
if not exist shield.config.json python "%SHIELD_DIR%\shield.py" init --force
python "%SHIELD_DIR%\shield.py" detect .
python "%SHIELD_DIR%\shield.py" protect --config shield.config.json --project . --i-own-this-code --platform auto
