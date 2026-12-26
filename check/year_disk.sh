export CARGO_PROFILE_DEV_OPT_LEVEL=1
exec uv run -q --no-project -p 3.14 --with python-minifier==3.4.0 python -B check/year.py --disk 40
