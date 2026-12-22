"""``python -m ode_solver`` giriş noktası."""

import argparse
import sys


def main():
    parser = argparse.ArgumentParser(
        prog="ode-solver", description="Birinci mertebe diferansiyel denklem çözücü"
    )
    parser.add_argument("--cli", action="store_true", help="pencere yerine terminalde çalış")
    parser.add_argument("--plot", metavar="DOSYA", help="terminalde grafiği bu dosyaya kaydet")
    arguments = parser.parse_args()

    if arguments.cli or arguments.plot:
        from . import cli

        return cli.run(plot_path=arguments.plot)

    from .gui import run

    run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
