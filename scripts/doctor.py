#!/usr/bin/env python3
import os

API_KEYS = ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY")


def main():
    names = set(os.environ)
    for name in API_KEYS:
        if name in names:
            print(f"Warning: {name} is set. Your host may use paid API billing instead of your account quota.")
            print(f"To use your account quota, run `unset {name}` in the shell that starts your host, "
                  "then restart the host and sign in there.")


if __name__ == "__main__":
    main()
