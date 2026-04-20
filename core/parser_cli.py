import argparse
class ParserCLI:
    def parse(self):
        parser = argparse.ArgumentParser()

        parser.add_argument("app", help="hpl or stream")
        parser.add_argument("--build", action="store_true")
        parser.add_argument("--run", action="store_true")
        parser.add_argument("--plot", action="store_true")
        return parser.parse_args()