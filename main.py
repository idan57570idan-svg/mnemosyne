#!/usr/bin/env python3
"""Mnemosyne — entry points.

  python main.py api          # Start FastAPI server
  python main.py cli <args>   # Rich CLI
  python main.py bench        # Run Memory Olympics benchmark
"""
import sys
import os


def main():
    if len(sys.argv) < 2:
        print("Usage: python main.py [api|cli|bench] ...")
        sys.exit(1)

    cmd = sys.argv[1]

    if cmd == "api":
        import uvicorn
        port = int(os.environ.get("PORT", 8000))
        uvicorn.run("src.api.main:app", host="0.0.0.0", port=port, reload=False)

    elif cmd == "cli":
        sys.argv = [sys.argv[0]] + sys.argv[2:]
        from src.cli.dashboard import main as cli_main
        cli_main()

    elif cmd == "bench":
        sys.argv = [sys.argv[0]] + sys.argv[2:]
        from bench.run_bench import main as bench_main
        bench_main()

    else:
        print(f"Unknown command: {cmd}")
        sys.exit(1)


if __name__ == "__main__":
    main()
