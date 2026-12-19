import os
import sys

if __name__ == "__main__":
    if os.geteuid() == 0:
        sys.exit("Uruchom grę na zwykłym koncie, bez sudo.")
    os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
    from core.engine import App

    App((1024, 600) if "--okno" in sys.argv else None).run()
