@echo off
echo Installing Doc‑Redactor dependencies...


echo Installing Python packages from requirements.txt...
python -m pip install -r requirements.txt

echo Installing spaCy English model...
python -m spacy download en_core_web_sm

echo Installation complete.
pause