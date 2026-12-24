#!/usr/bin/env python3
"""One Chromium session for a whole test run, hidden so testing does not take over the machine.

    test_browser.py start [--headed]   start it; does nothing if it is already running
    test_browser.py status
    test_browser.py stop               when all testing is done

Step scripts attach to it instead of launching a browser of their own:

    import os, sys
    sys.path.insert(0, os.path.expanduser("~/.claude/skills/iz-for-work/scripts"))
    from test_browser import session

    with session() as page:
        page.goto("http://localhost:8080/")
        page.screenshot(path="case1.png")

Leaving the "with" block only disconnects: the browser, its tab and its login stay.
It runs hidden unless TEST_HEADLESS=false in config/workflow.env or --headed is given.
"""
import argparse
import contextlib
import os
import subprocess
import sys
import time
import urllib.request

from playwright.sync_api import sync_playwright

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROFILE_DIR = os.path.expanduser("~/.iz-for-work/browser-profile")
PORT_FILE = os.path.join(PROFILE_DIR, "DevToolsActivePort")  # written by Chromium itself
VIEWPORT = {"width": 1440, "height": 900}
LOCAL = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def headless_from_config():
    try:
        with open(os.path.join(SKILL_DIR, "config", "workflow.env"), encoding="utf-8") as f:
            for line in f:
                key, _, value = line.strip().partition("=")
                if key == "TEST_HEADLESS":
                    return value.strip().strip("\"'").lower() != "false"
    except OSError:
        pass
    return True


def endpoint():
    """URL of the running test browser, or None."""
    try:
        with open(PORT_FILE, encoding="utf-8") as f:
            url = "http://127.0.0.1:%d" % int(f.readline())
        LOCAL.open(url + "/json/version", timeout=2).close()
        return url
    except (OSError, ValueError):
        return None


def start(headless=None):
    """Return the URL of the test browser, starting it first if needed."""
    url = endpoint()
    if url:
        return url
    if headless is None:
        headless = headless_from_config()
    os.makedirs(PROFILE_DIR, exist_ok=True)
    with contextlib.suppress(FileNotFoundError):
        os.remove(PORT_FILE)
    with sync_playwright() as p:
        executable = p.chromium.executable_path
    args = [executable, "--user-data-dir=" + PROFILE_DIR, "--remote-debugging-port=0",
            "--no-first-run", "--no-default-browser-check", "--password-store=basic",
            "--use-mock-keychain", "--window-size=%d,%d" % (VIEWPORT["width"], VIEWPORT["height"])]
    if headless:
        args.append("--headless=new")
    args.append("about:blank")
    subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True)
    for _ in range(80):
        url = endpoint()
        if url:
            return url
        time.sleep(0.25)
    sys.exit("The test browser did not start")


def stop():
    """Close the test browser. False if it was not running."""
    url = endpoint()
    if not url:
        return False
    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp(url)
        with contextlib.suppress(Exception):  # the connection drops as it closes
            browser.new_browser_cdp_session().send("Browser.close")
    for _ in range(40):
        if not endpoint():
            return True
        time.sleep(0.25)
    sys.exit("The test browser is still running")


@contextlib.contextmanager
def session(headless=None):
    """The one test tab, kept between scripts."""
    url = start(headless)
    with sync_playwright() as p:
        context = p.chromium.connect_over_cdp(url).contexts[0]
        page = context.pages[0] if context.pages else context.new_page()
        page.set_viewport_size(VIEWPORT)
        yield page


def main():
    parser = argparse.ArgumentParser(description="One browser session for a whole test run")
    parser.add_argument("command", choices=["start", "status", "stop"])
    parser.add_argument("--headed", action="store_true", help="show the window")
    args = parser.parse_args()
    if args.command == "status":
        print("running" if endpoint() else "not running")
    elif args.command == "stop":
        print("stopped" if stop() else "not running")
    elif endpoint():
        print("already running (stop it first to switch between hidden and headed)")
    else:
        start(False if args.headed else None)
        print("started")


if __name__ == "__main__":
    main()
