import argparse
import json
from .runtime import Run, SCENARIOS


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", choices=SCENARIOS, default="normal")
    parser.add_argument("--global-only", action="store_true")
    parser.add_argument("--no-retry", action="store_true")
    parser.add_argument("--stop-after", type=int)
    args = parser.parse_args()
    run = Run(args.scenario, social=not args.global_only, retries=int(not args.no_retry))
    if args.stop_after is not None:
        for _ in range(args.stop_after):
            run.step()
        run.stop()
    print(json.dumps(run.finish().trace(), indent=2))


if __name__ == "__main__":
    main()
