import sys

if not __package__ or sys.argv[1:2] in (["demo"], ["reference"]):
    if __package__:
        from .demo import main
    else:
        from demo import main
    main()
else:
    from pyrat.cli import app
    app()
