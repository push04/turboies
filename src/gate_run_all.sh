export PYTHONIOENCODING=utf-8
for n in 2007 2008 2009 2010 2011 2019_1 2019_2 2020_1 2020_2 2021_1 2021_2; do python -I src/gate_extract.py ${n%%_*} ME$n --ocr 2>&1 | grep -v -i warn | tail -2; done
for n in 2012 2013 2014 2015 2016 2017_1 2017_2 2018_1 2018_2 2022_1 2022_2 2023 2024 2025 2026; do python -I src/gate_extract.py ${n%%_*} ME$n 2>&1 | grep -v -i warn | tail -2; done
